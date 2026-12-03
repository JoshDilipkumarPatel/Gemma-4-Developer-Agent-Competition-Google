"""Generate the G37-locked v3 snapshot + multi-turn LoRA training & OOD evaluation Kaggle notebook."""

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
    spec = PRESET_ARMS[arm_name]
    files = build_arm_files(spec)
    return json.dumps(files, ensure_ascii=True)


def build_notebook() -> dict:
    nb = {
        "cells": [],
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": []},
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
        """# Gemma-4 31B LoRA v3: Multi-Turn Parity + Conservative Adapter + Val-Loss Checkpoint Selection

Fixes the three training-time defects diagnosed behind `submission_v2` (`0.10`):
1. **Multi-Turn Trajectory Modes (`g37_locked_v3`)**: Trains on `edit_from_read`, `reject_distractor_edit`, `recover_read_after_edit_error`, `verify_after_edit`, and `stop_after_verify` (`target_tool_call=None`, clean `<turn|>` termination) with varied AST-symbol thoughts.
2. **Exact Token Boundary Parity (`f_ids[:len(p_ids)] == p_ids`)**: Verifies native `apply_chat_template` prefix tokens match full-sequence tokens element-by-element so loss masks never drift onto tool-call/channel control tokens (`0` `\\ufffd`, `0` leaked tags).
3. **Conservative LoRA + Held-Out Validation Selection**: `r=8`, `lora_alpha=8`, last `16` language layers (`44..59`), `LR=1.5e-5`, `EPOCHS=2`, `MAX_SEQ_LEN=3584` (on L4), stratified mode sampling (`<=320` seqs/epoch) under a `240`-min wall cap, selecting the minimum `eval_indomain` validation loss checkpoint before OOD/multi-turn gating and packaging BOTH `submission_v3.zip` (`b1_lora_scout_6m`) and `submission_v3_d3critic.zip` (`b2_d3g6_critic_lora_6m`).

### Required Kaggle Inputs & Settings
- **Accelerator**: **GPU L4 x4** (`NvidiaL4`)
- **Model (Required)**: `google/gemma-4` -> `Transformers` -> **`gemma-4-31b-it-qat-q4_0-unquantized` (v2)**
- **Dataset (Required)**: **`joshdilipkumarpatel/gamma4-edit-lora-v3-data`**
- **Dataset (Required if Internet Off)**: **`joshdilipkumarpatel/train-wheels`** (plus **`joshdilipkumarpatel/wheels`**)"""
    )

    add_code(
        """# Cell 1: Offline-Resilient Environment Setup & Hardware Check
import gc
import importlib
import json
import os
import socket
import subprocess
import sys
from collections import Counter
from pathlib import Path

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

def check_internet(timeout=2):
    try:
        socket.create_connection(("pypi.org", 443), timeout=timeout)
        return True
    except OSError:
        return False

online = check_internet()
print(f"Internet Connectivity: {'ONLINE' if online else 'OFFLINE'}")

missing = []
for mod in ["peft", "bitsandbytes", "accelerate", "yaml"]:
    try:
        __import__(mod)
    except ImportError:
        missing.append(mod)

if missing:
    print(f"Installing missing packages: {missing}")
    if online:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--upgrade"] + missing, check=False)
    else:
        whls = list(Path("/kaggle/input").rglob("*.whl")) if Path("/kaggle/input").is_dir() else []
        for target_pkg in missing:
            matching = [w for w in whls if target_pkg.replace("-", "_") in w.name.lower().replace("-", "_")]
            for w in matching:
                res = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-index", "--find-links", str(w.parent), str(w)], check=False)
                if res.returncode == 0:
                    print(f"  Installed {target_pkg} from {w.name}")
                    break

importlib.invalidate_caches()
try:
    import bitsandbytes
    import transformers.utils.import_utils as iu
    iu._bitsandbytes_available = True
    if hasattr(iu.is_bitsandbytes_available, "cache_clear"):
        iu.is_bitsandbytes_available.cache_clear()
except ImportError as exc:
    raise RuntimeError("bitsandbytes unavailable — attach 'joshdilipkumarpatel/train-wheels'") from exc

try:
    import peft.import_utils as _peft_iu
    _peft_iu.is_torchao_available = lambda: False
except Exception:
    pass

import torch
assert torch.cuda.is_available(), "Enable GPU (L4 x4 recommended) in Kaggle settings."
gpu_vrams = []
for i in range(torch.cuda.device_count()):
    prop = torch.cuda.get_device_properties(i)
    free, total = torch.cuda.mem_get_info(i)
    gpu_vrams.append(total / (1024**3))
    print(f"  [GPU {i}] {prop.name} | Free: {free/(1024**3):.2f} GiB / Total: {total/(1024**3):.2f} GiB")

IS_L4 = any(v >= 22.0 for v in gpu_vrams)
print(f"Hardware Tier: {'L4 (High VRAM)' if IS_L4 else 'T4 x2 (Memory-Constrained)'}")"""
    )

    tools_json = json.dumps(SWEGEMMA_TOOLS, indent=2)
    add_code(
        f"""# Cell 2: Discover g37_locked_v3 Multi-Turn Datasets & Verify Schema
import json
from collections import Counter
from pathlib import Path

SWEGEMMA_TOOLS = json.loads({tools_json!r})

def find_v3_manifest() -> Path | None:
    if Path("/kaggle/input").is_dir():
        hits = sorted(Path("/kaggle/input").rglob("data_contract_manifest.json"))
        # Prefer explicit v3 datasets when multiple versions are attached.
        hits.sort(key=lambda p: ("v3" in str(p).lower(), len(p.parts)), reverse=True)
        for h in hits:
            try:
                m = json.loads(h.read_text(encoding="utf-8"))
                if m.get("schema_version") == "g37_locked_v3":
                    return h
            except Exception:
                continue
        if hits:
            return hits[0]
    local = Path("./data/edit_lora_v3/data_contract_manifest.json")
    return local if local.is_file() else None

manifest_path = find_v3_manifest()
assert manifest_path is not None, "Attach 'joshdilipkumarpatel/gamma4-edit-lora-v3-data' to Inputs!"
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
assert manifest.get("schema_version") == "g37_locked_v3", (
    f"Expected g37_locked_v3 manifest, got {{manifest.get('schema_version')}} at {{manifest_path}}"
)
DATA_DIR = manifest_path.parent
print(f"Using v3 dataset directory: {{DATA_DIR}}")
print(json.dumps({{k: v for k, v in manifest.items() if k != "artifacts"}}, indent=2))

train_rows = [json.loads(l) for l in (DATA_DIR / "train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_id_rows = [json.loads(l) for l in (DATA_DIR / "eval_indomain.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_ood_rows = [json.loads(l) for l in (DATA_DIR / "eval_ood_requests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
canary_rows = [json.loads(l) for l in (DATA_DIR / "canary_prompts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

print("Train mode mix   :", dict(Counter(r["mode"] for r in train_rows)))
print("Eval-ID mode mix :", dict(Counter(r["mode"] for r in eval_id_rows)))
print("Eval-OOD mode mix:", dict(Counter(r["mode"] for r in eval_ood_rows)))"""
    )

    add_code(
        r"""# Cell 3: Native Gemma-4 Chat Template Serialization & Exact Prefix Token Boundary Gate
from transformers import AutoTokenizer

def find_train_model() -> str:
    candidates = [
        Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/2"),
        Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/1"),
        Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized"),
        Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it/1"),
    ]
    for c in candidates:
        if c.exists() and (c / "config.json").is_file():
            return str(c)
    if Path("/kaggle/input").is_dir():
        for cfg in Path("/kaggle/input").rglob("config.json"):
            p = str(cfg.parent).lower()
            if "gemma-4-31b" in p and "w4a16" not in p and any(cfg.parent.glob("*.safetensors")):
                return str(cfg.parent)
    raise FileNotFoundError("Attached Gemma-4 31B checkpoint not found under /kaggle/input!")

TRAIN_MODEL_PATH = find_train_model()
print(f"Training base checkpoint: {TRAIN_MODEL_PATH}")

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
    # Render prompt prefix and full conversation using strictly aligned native Gemma-4 tokens.
    prefix_text = apply_tpl(rec["messages"], add_gen=True)
    target_assistant = build_target_assistant(rec)
    full_text = apply_tpl(rec["messages"] + [target_assistant], add_gen=False)

    assert full_text.startswith(prefix_text), (
        f"Template prefix mismatch on mode={rec.get('mode')}: prefix_tail={prefix_text[-80:]!r} vs full_tail={full_text[max(0, len(prefix_text)-80):len(prefix_text)+80]!r}"
    )
    completion_text = full_text[len(prefix_text):]

    thought = (rec.get("target_thought") or "").strip()
    if thought and thought not in completion_text:
        # Only wrap cleanly if the template omitted thought when tool_calls/content co-occur.
        completion_text = f"<|channel>thought\n{thought}<channel|>" + completion_text
        full_text = prefix_text + completion_text

    assert completion_text.count("<|channel>thought") <= 1, f"Duplicate thought open tag: {completion_text[:200]}"
    assert "<|thought|>" not in completion_text and "<|tool_call_end|>" not in completion_text, "Synthetic tag leak!"
    return prefix_text, completion_text, full_text

# Sample one tool-call row and one stop_after_verify row before encoding everything.
for sample_mode in ("edit_from_read", "stop_after_verify"):
    sample_rec = next((r for r in train_rows if r["mode"] == sample_mode), None)
    assert sample_rec is not None, f"Missing sample mode {sample_mode} in train_rows"
    sp, sc, sf = render_prompt_and_target(sample_rec)
    sp_ids = tokenizer(sp, add_special_tokens=False)["input_ids"]
    sf_ids = tokenizer(sf, add_special_tokens=False)["input_ids"]
    assert sf_ids[:len(sp_ids)] == sp_ids, f"Exact token prefix check FAILED on {sample_mode}!"
    print(f"[Sample {sample_mode:17s}] prefix_toks={len(sp_ids)} comp_toks={len(sf_ids)-len(sp_ids)} prefix_tail={sp[-60:]!r}")
    print(f"  completion[:220]={sc[:220]!r}")

MAX_SEQ_LEN = 3584 if IS_L4 else 2560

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
        if comp_len <= 0 or cut <= 0:
            continue
        encoded.append({
            "instance_id": rec["instance_id"],
            "mode": rec["mode"],
            "input_ids": f_ids,
            "labels": labels,
            "comp_len": comp_len,
        })
    print(
        f"[{split_label:13s}] MAX_SEQ_LEN={MAX_SEQ_LEN} | Kept {len(encoded)}/{len(rows)} "
        f"(dropped_len={dropped_len}, dropped_boundary={dropped_boundary})"
    )
    assert dropped_boundary == 0, f"Detected {dropped_boundary} boundary mismatches in {split_label}!"
    return encoded

encoded_train = encode_rows(train_rows, "train")
encoded_eval_id = encode_rows(eval_id_rows, "eval_indomain")
assert len(encoded_train) >= 200 and len(encoded_eval_id) >= 12, "Insufficient encoded rows for v3 training!" """
    )

    add_code(
        r"""# Cell 4: Conservative 16-Layer Language LoRA (r=8) + Eval-Loss Checkpoint Selection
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

# Target ONLY last 16 text language_model layers (44..59 on 60-layer Gemma-4 31B).
n_lang_layers = int(getattr(getattr(model.config, "text_config", model.config), "num_hidden_layers", 60))
start_layer = max(0, n_lang_layers - 16)
layer_regex = "|".join(str(i) for i in range(start_layer, n_lang_layers))
target_regex = rf".*\.language_model\.layers\.({layer_regex})\.(self_attn|mlp)\.(q|k|v|o|gate|up|down)_proj$"

peft_config = LoraConfig(
    r=8,
    lora_alpha=8,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=target_regex,
)

model = get_peft_model(model, peft_config)
model.print_trainable_parameters()
trainable_params = [p for p in model.parameters() if p.requires_grad]
assert len(trainable_params) > 0 and sum(p.numel() for p in trainable_params) > 0, "No trainable LoRA parameters!"

base_fwd_sig = inspect.signature(model.get_base_model().forward)
USE_LOGITS_TO_KEEP = "logits_to_keep" in base_fwd_sig.parameters
print(f"Native logits_to_keep completion-only cross-entropy: {USE_LOGITS_TO_KEEP}")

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
            except TypeError as exc:
                print(f"WARN: logits_to_keep unsupported ({exc}); falling back.")
                USE_LOGITS_TO_KEEP = False
        out = model(input_ids=ids, labels=labs)
        return out.loss

def stratified_sample(items: list[dict], cap: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    by_mode: dict[str, list[dict]] = {}
    for it in items:
        by_mode.setdefault(it["mode"], []).append(it)
    for bucket in by_mode.values():
        rng.shuffle(bucket)
    picked: list[dict] = []
    modes = sorted(by_mode.keys())
    idx_map = {m: 0 for m in modes}
    while len(picked) < cap:
        progressed = False
        for m in modes:
            pos = idx_map[m]
            if pos < len(by_mode[m]):
                picked.append(by_mode[m][pos])
                idx_map[m] = pos + 1
                progressed = True
                if len(picked) >= cap:
                    break
        if not progressed:
            break
    rng.shuffle(picked)
    return picked

EVAL_SUBSET = stratified_sample(encoded_eval_id, cap=24, seed=777)
print("Fixed validation subset mix:", dict(Counter(r["mode"] for r in EVAL_SUBSET)))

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
LR_INIT = 1.5e-5
MAX_GRAD_NORM = 0.1
MAX_TRAIN_SAMPLES_PER_EPOCH = 320
MAX_TRAIN_MINUTES = 240.0
EVAL_EVERY_STEPS = 20

steps_per_epoch = max(1, math.ceil(min(len(encoded_train), MAX_TRAIN_SAMPLES_PER_EPOCH) / GRAD_ACCUM))
total_steps = steps_per_epoch * EPOCHS
warmup_steps = max(2, int(total_steps * 0.10))

try:
    import bitsandbytes as bnb
    optimizer = bnb.optim.PagedAdamW8bit((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)
    print("Optimizer: PagedAdamW8bit")
except Exception:
    optimizer = AdamW((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)
    print("Optimizer: AdamW")

def lr_schedule(step_idx: int) -> float:
    if step_idx < warmup_steps:
        return LR_INIT * float(step_idx + 1) / float(warmup_steps)
    prog = float(step_idx - warmup_steps) / float(max(1, total_steps - warmup_steps))
    return 0.1 * LR_INIT + 0.9 * LR_INIT * 0.5 * (1.0 + math.cos(math.pi * prog))

BEST_CKPT_DIR = Path("/kaggle/working/best_edit_lora_v3")
if BEST_CKPT_DIR.exists():
    shutil.rmtree(BEST_CKPT_DIR)

init_eval_loss = evaluate_validation_loss()
best_eval_loss = init_eval_loss
best_step = 0
best_lora_state = None
print(f"[Val Step   0] Initial held-out eval_indomain loss = {init_eval_loss:.4f}")

eval_log = [{"step": 0, "eval_loss": round(init_eval_loss, 4)}]
train_log = []
step = 0
ema = None
wall_stop = False
t0 = time.time()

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
        if BEST_CKPT_DIR.exists():
            shutil.rmtree(BEST_CKPT_DIR)
        BEST_CKPT_DIR.mkdir(parents=True, exist_ok=True)
        model.save_pretrained(BEST_CKPT_DIR, safe_serialization=True)

for epoch in range(EPOCHS):
    epoch_items = stratified_sample(encoded_train, cap=MAX_TRAIN_SAMPLES_PER_EPOCH, seed=100 + epoch)
    optimizer.zero_grad(set_to_none=True)
    accum_loss = 0.0
    micro_n = 0

    for idx_pos, item in enumerate(epoch_items):
        if (time.time() - t0) / 60.0 >= MAX_TRAIN_MINUTES:
            print(f"Time guard reached ({MAX_TRAIN_MINUTES:.0f} min); stopping training cleanly.")
            wall_stop = True
            break

        loss_val = compute_item_loss(item)
        if not torch.isfinite(loss_val):
            print(f"WARN: skipping non-finite loss at epoch {epoch+1} idx {idx_pos}")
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
            train_log.append({"step": step, "epoch": epoch + 1, "loss": round(raw_l, 4), "ema": round(ema, 4), "lr": lr_now})

            if step % 5 == 0 or step == total_steps - 1:
                print(f"Step {step:3d}/{total_steps} | Epoch {epoch+1} | Loss: {raw_l:.4f} | EMA: {ema:.4f} | LR: {lr_now:.2e}")

            step += 1
            if step % EVAL_EVERY_STEPS == 0:
                maybe_save_best(step, f"ep{epoch+1}_mid")

    maybe_save_best(step, f"ep{epoch+1}_end")
    if wall_stop:
        break

assert best_lora_state is not None and best_eval_loss < init_eval_loss, (
    f"No checkpoint improved over step-0 eval_loss ({best_eval_loss:.4f} vs {init_eval_loss:.4f})!"
)
model.load_state_dict(best_lora_state, strict=False)
print(f"Restored best adapter weights from step {best_step} (eval_loss: {init_eval_loss:.4f} -> {best_eval_loss:.4f}) in {(time.time() - t0)/60:.1f} min.")"""
    )

    add_code(
        r"""# Cell 5: Unique-Instance OOD & Multi-Turn Parity Gate — Base vs Best v3 Adapter
import torch

model.eval()
if hasattr(model, "gradient_checkpointing_disable"):
    model.gradient_checkpointing_disable()

def take_unique(rows: list[dict], mode_filter: str, limit: int) -> list[dict]:
    out, seen = [], set()
    for r in rows:
        if r["mode"] != mode_filter:
            continue
        iid = r["instance_id"]
        if iid not in seen:
            seen.add(iid)
            out.append(r)
            if len(out) >= limit:
                break
    return out

eval_panel = (
    take_unique(eval_ood_rows, "edit_from_read", 4)
    + take_unique(eval_id_rows, "edit_from_read", 2)
    + take_unique(eval_id_rows, "recover_read_after_edit_error", 2)
    + take_unique(eval_id_rows, "stop_after_verify", 2)
)

def run_eval_pair(rec: dict, disable_adapter: bool) -> str:
    prefix_txt, _, _ = render_prompt_and_target(rec)
    inputs = tokenizer(prefix_txt, return_tensors="pt").to(first_dev)
    with torch.no_grad():
        if disable_adapter and hasattr(model, "disable_adapter"):
            with model.disable_adapter():
                out = model.generate(**inputs, max_new_tokens=320, do_sample=False, pad_token_id=tokenizer.eos_token_id)
        else:
            out = model.generate(**inputs, max_new_tokens=320, do_sample=False, pad_token_id=tokenizer.eos_token_id)
    gen_ids = out[0][inputs["input_ids"].shape[1]:]
    return tokenizer.decode(gen_ids, skip_special_tokens=False)

differs_cnt = 0
ufffd_cnt = 0
edit_ok = 0
stop_ok = 0

for rec in eval_panel:
    base_txt = run_eval_pair(rec, disable_adapter=True)
    adap_txt = run_eval_pair(rec, disable_adapter=False)
    differs = base_txt != adap_txt
    has_ufffd = chr(0xFFFD) in adap_txt
    differs_cnt += int(differs)
    ufffd_cnt += int(has_ufffd)
    mode = rec["mode"]
    extra = ""
    if mode == "edit_from_read":
        has_edit = "edit_file" in adap_txt
        gold_old = rec["verify"]["old_string"]
        anchor = any(ln.strip() and ln in adap_txt for ln in gold_old.splitlines())
        edit_ok += int(has_edit and anchor)
        extra = f"edit={has_edit} anchor={anchor}"
    elif mode == "recover_read_after_edit_error":
        rec_ok = "read_file" in adap_txt
        extra = f"read_recover={rec_ok}"
    elif mode == "stop_after_verify":
        clean_stop = "<|tool_call>" not in adap_txt
        stop_ok += int(clean_stop)
        extra = f"clean_stop={clean_stop}"
    print(f"[{rec['split']:17s}] {rec['instance_id']:14s} ({mode:29s}) | differs={differs} | ufffd={has_ufffd} | {extra}")

print(f"\nCell 5 Summary ({len(eval_panel)} unique rows): differs={differs_cnt}/{len(eval_panel)} | ufffd={ufffd_cnt} | stop_clean={stop_ok}/2")
assert ufffd_cnt == 0, f"Detected {ufffd_cnt} U+FFFD replacement chars in v3 generation!" """
    )

    b3_json = _encode_arm_files_literal("b3_public_prompt_lora_6m")
    b2_json = _encode_arm_files_literal("b2_d3g6_critic_lora_6m")
    add_code(
        f"""# Cell 6: Export Best v3 Adapter + Package Both b3 (Public Prompt+Scout+LoRA) and b2 (D3 Critic+LoRA) Bundles
import hashlib
import shutil
import zipfile
from safetensors import safe_open

OUT_DIR = Path("/kaggle/working/edit_lora_v3")
if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)
OUT_DIR.mkdir(parents=True, exist_ok=True)
model.save_pretrained(OUT_DIR, safe_serialization=True)

cfg_p = OUT_DIR / "adapter_config.json"
cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
cfg["base_model_name_or_path"] = "google/gemma-4-31b-it-qat-w4a16-ct"
cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

b_vals = []
with safe_open(OUT_DIR / "adapter_model.safetensors", framework="pt", device="cpu") as sf:
    for k in sf.keys():
        t = sf.get_tensor(k)
        assert not torch.isnan(t).any(), f"NaN in {{k}}"
        assert not torch.isinf(t).any(), f"Inf in {{k}}"
        if "lora_B" in k:
            b_vals.append(t.float().reshape(-1))
b_cat = torch.cat(b_vals)
b_rms = float(torch.sqrt(torch.mean(b_cat ** 2)))
print(f"Static Audit: {{len(b_vals)}} lora_B tensors | RMS={{b_rms:.6f}} | nonzero={{(b_cat != 0).float().mean()*100:.2f}}%")
assert b_rms > 0.0, "FAIL: lora_B is all zeros!"

provenance = {{
    "schema_version": "g37_locked_v3",
    "r": 8,
    "lora_alpha": 8,
    "target_layers": f"{{start_layer}}..{{n_lang_layers - 1}}",
    "lr": LR_INIT,
    "epochs": EPOCHS,
    "max_seq_len": MAX_SEQ_LEN,
    "init_eval_loss": round(init_eval_loss, 4),
    "best_eval_loss": round(best_eval_loss, 4),
    "best_step": best_step,
    "eval_log": eval_log,
    "lora_B_rms": round(b_rms, 6),
}}
(OUT_DIR / "v3_provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")

B3_FILES = json.loads({b3_json!r})
B2_FILES = json.loads({b2_json!r})

def build_and_verify_zip(files_map: dict[str, str], pkg_dir: Path, zip_path: Path) -> None:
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
    locate_p = pkg_dir / "skills" / "content-scout" / "scripts" / "locate.py"
    if locate_p.is_file():
        loc_txt = locate_p.read_text(encoding="utf-8")
        assert chr(92) not in loc_txt, "Backslash found in locate.py!"
        compile(loc_txt, str(locate_p), "exec")
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(pkg_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(pkg_dir).as_posix())
    with zipfile.ZipFile(zip_path, "r") as zf:
        unpacked = sum(i.file_size for i in zf.infolist())
        assert unpacked < 3 * (1024 ** 3), f"Exceeds 3 GiB: {{unpacked}}"
        assert "thinking_level: medium" in zf.read("configs/sampling.yaml").decode("utf-8")
        assert "max_time_minutes: 6" in zf.read("eval_config.yaml").decode("utf-8")
        assert "max_tool_calls: 28" in zf.read("eval_config.yaml").decode("utf-8")
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    print(f"Packaged {{zip_path.name}} ({{len(files_map)+2}} files, {{unpacked/1e6:.2f}} MB unpacked) | SHA-256: {{sha}}")

ZIP_PATH = Path("/kaggle/working/submission_v3.zip")
ZIP_D3_PATH = Path("/kaggle/working/submission_v3_d3critic.zip")
build_and_verify_zip(B3_FILES, Path("/kaggle/working/submission_v3"), ZIP_PATH)
build_and_verify_zip(B2_FILES, Path("/kaggle/working/submission_v3_d3critic"), ZIP_D3_PATH)"""
    )

    add_code(
        """# Cell 7: NB8 vLLM Multi-Turn Parity Canary Gate Reminder
print("NEXT STEP BEFORE LEADERBOARD:")
print("1. Inspect best_eval_loss vs init_eval_loss above (must drop cleanly).")
print("2. Attach '/kaggle/working/edit_lora_v3' (or output dataset 'gamma4-edit-lora-v3') + 'submission_v3.zip' to 'nb8_vllm_canary.ipynb' on L4x4.")
print("3. Confirm all NB8 gates pass (0 U+FFFD, 0 leaked tags in 6-turn stress loop, deterministic, |logprob_delta| > 0.05) before submitting!")"""
    )

    add_code(
        """# Cell 8: Download Links for submission_v3.zip and submission_v3_d3critic.zip
import base64
from IPython.display import FileLink, HTML, display

for z in (ZIP_PATH, ZIP_D3_PATH):
    if z.is_file():
        display(FileLink(str(z.name)))"""
    )

    return nb


def main() -> None:
    nb = build_notebook()
    out_dir = _ROOT / "kernels" / "v3_train_eval"
    out_dir.mkdir(parents=True, exist_ok=True)
    nb_path = out_dir / "train_gemma4_v3_and_canary_kaggle.ipynb"
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"Wrote verified v3 notebook ({len(nb['cells'])} cells): {nb_path}")

    meta = {
        "id": "joshdilipkumarpatel/train-g4-lora-v3",
        "title": "Train G4 LoRA v3",
        "code_file": "train_gemma4_v3_and_canary_kaggle.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": ["gpu"],
        "dataset_sources": [
            "joshdilipkumarpatel/gamma4-edit-lora-v3-data",
            "joshdilipkumarpatel/train-wheels",
            "joshdilipkumarpatel/wheels",
        ],
        "kernel_sources": [],
        "competition_sources": ["gemma-4-developer-agent"],
        "model_sources": [
            "google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/2"
        ],
        "docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
        "machine_shape": "NvidiaL4",
    }
    meta_path = out_dir / "kernel-metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Wrote metadata: {meta_path}")


if __name__ == "__main__":
    main()

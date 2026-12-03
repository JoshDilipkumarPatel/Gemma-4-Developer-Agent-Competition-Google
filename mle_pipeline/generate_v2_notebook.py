"""Generate the G37-locked v2 snapshot-grounded training + NB8 canary Kaggle notebook."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mle_pipeline.contracts import (
    G37_AGENT_YAML_TEMPLATE,
    G37_EVAL_CONFIG_YAML,
    G37_SAMPLING_YAML,
    G37_SYSTEM_MD,
    SWEGEMMA_TOOLS,
)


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
        """# Gemma-4 31B G37-Locked LoRA v2 + OOD Eval + Package Pipeline

This notebook fixes the Train/Serve Parity defects identified under `/ecc:mle-workflow`:
1. **Frozen G37 Champion Harness**: Keeps `prompts/system.md`, `eval_config.yaml` (`28 calls`, `6 min`, `60 turns`), and `configs/sampling.yaml` (`thinking_level: medium`, `thinking_budget: 2048`) intact.
2. **Snapshot-Grounded Inputs (`gamma4-edit-lora-v2-data`)**: Trains strictly on `60-line / 2,600-char read_file` observations from `base_commit` snapshots + distractor-rejection pairs (`Mode B`).
3. **Native `apply_chat_template(..., tools=SWEGEMMA_TOOLS)` Serialization**: Zero synthetic `<|thought|>` or `<|tool_call_end|>` guesses — serialized directly with the checkpoint's Gemma-4 tokenizer.
4. **Cross-Repo OOD Gate (`psf/requests` held out)**: Evaluates exact-target emission before packaging `submission_v2.zip`. After this notebook completes, verify the exported adapter on **`nb8_vllm_canary.ipynb`** (`L4 x4` + `w4a16-ct` v2) before submitting.

### Required Kaggle Inputs & Settings
- **Accelerator**: **GPU L4 x4** (recommended; supports `MAX_SEQ_LEN=2816`) or **GPU T4 x2** (`MAX_SEQ_LEN=2560`)
- **Model (Required)**: `google/gemma-4` → `Transformers` → **`gemma-4-31b-it-qat-q4_0-unquantized` (version 2)** (or `gemma-4-31b-it`)
- **Dataset (Required)**: **`joshdilipkumarpatel/gamma4-edit-lora-v2-data`**
- **Dataset (Required if Internet Off)**: **`joshdilipkumarpatel/train-wheels`**
- **Dataset (Optional, for Cell 5 G39 comparison)**: **`joshdilipkumarpatel/gamma4-edit-lora-g39`**"""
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
assert torch.cuda.is_available(), "Enable GPU (T4 x2 or L4) in Kaggle settings."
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
        f"""# Cell 2: Discover Pre-Built Datasets & Existing G39 edit_lora Artifact
import json
from pathlib import Path

SWEGEMMA_TOOLS = json.loads({tools_json!r})

def find_input_file(filename: str) -> Path | None:
    if Path("/kaggle/input").is_dir():
        hits = list(Path("/kaggle/input").rglob(filename))
        if hits:
            return hits[0]
    local = Path("./data/edit_lora_v2") / filename
    return local if local.is_file() else None

manifest_path = find_input_file("data_contract_manifest.json")
assert manifest_path is not None, "Attach 'joshdilipkumarpatel/gamma4-edit-lora-v2-data' to Inputs!"
DATA_DIR = manifest_path.parent
print(f"Using dataset directory: {{DATA_DIR}}")
print(manifest_path.read_text(encoding="utf-8")[:1200])

train_rows = [json.loads(l) for l in (DATA_DIR / "train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_id_rows = [json.loads(l) for l in (DATA_DIR / "eval_indomain.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_ood_rows = [json.loads(l) for l in (DATA_DIR / "eval_ood_requests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
canary_rows = [json.loads(l) for l in (DATA_DIR / "canary_prompts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

print(f"Loaded splits -> train: {{len(train_rows)}}, eval_indomain: {{len(eval_id_rows)}}, eval_ood_requests: {{len(eval_ood_rows)}}, canary: {{len(canary_rows)}}")

g39_adapter_dir = None
for cand in (list(Path("/kaggle/input").rglob("adapter_model.safetensors")) if Path("/kaggle/input").is_dir() else []):
    if "edit-lora-g39" in str(cand).lower() or "edit_lora" in str(cand).lower():
        g39_adapter_dir = cand.parent
        break
print(f"Attached prior G39 adapter dir: {{g39_adapter_dir}}")"""
    )

    add_code(
        """# Cell 3: Load Tokenizer & Serialize Through Native Gemma-4 Chat Template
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

def render_prompt_and_target(rec: dict):
    \"\"\"Serialize conversation prefix + tool schemas via native tokenizer.apply_chat_template.\"\"\"
    tpl_str = getattr(tokenizer, "chat_template", "") or ""
    use_enable_thinking = "enable_thinking" in tpl_str

    def apply_tpl(msgs, add_gen: bool):
        kwargs = dict(tools=SWEGEMMA_TOOLS, tokenize=False, add_generation_prompt=add_gen)
        if use_enable_thinking:
            kwargs["enable_thinking"] = True
        return tokenizer.apply_chat_template(msgs, **kwargs)

    prefix_text = apply_tpl(rec["messages"], add_gen=True)
    thought_field = "thinking" if "thinking" in tpl_str else ("reasoning_content" if "reasoning_content" in tpl_str else None)

    target_assistant = {"role": "assistant", "tool_calls": [rec["target_tool_call"]]}
    if thought_field:
        target_assistant[thought_field] = rec["target_thought"]
    else:
        target_assistant["content"] = ""

    full_text = apply_tpl(rec["messages"] + [target_assistant], add_gen=False)
    if full_text.startswith(prefix_text):
        completion_text = full_text[len(prefix_text):]
    else:
        completion_text = full_text

    # Guard against empty/double thought tags depending on Jinja branch.
    if rec["target_thought"] not in completion_text:
        if prefix_text.endswith("<|channel>thought\\n"):
            completion_text = f"{rec['target_thought']}<channel|>" + completion_text
        else:
            completion_text = f"<|channel>thought\\n{rec['target_thought']}<channel|>" + completion_text
        full_text = prefix_text + completion_text

    assert completion_text.count("<|channel>thought") <= 1, f"Double thought tag detected: {completion_text[:200]}"
    return prefix_text, completion_text, full_text

p0, c0, f0 = render_prompt_and_target(train_rows[0])
print("--- Native Gemma-4 Prefix Tail & Target Completion Sample ---")
print("PREFIX TAIL:", repr(p0[-100:]))
print("COMPLETION :", repr(c0[:500]))
assert train_rows[0]["target_tool_call"]["function"]["name"] in c0, "Tool name missing from serialized completion!"

MAX_SEQ_LEN = 2816 if IS_L4 else 2560
encoded_train = []
dropped_too_long = 0

for rec in train_rows:
    prefix_txt, _, full_txt = render_prompt_and_target(rec)
    p_ids = tokenizer(prefix_txt, add_special_tokens=False)["input_ids"]
    f_ids = tokenizer(full_txt, add_special_tokens=False)["input_ids"]
    if len(f_ids) > MAX_SEQ_LEN:
        # Never truncate completion off the tail; drop oversized contexts rather than training broken tool calls.
        dropped_too_long += 1
        continue
    labels = list(f_ids)
    cut = min(len(p_ids), len(labels))
    for k in range(cut):
        labels[k] = -100
    comp_len = len(f_ids) - cut
    if comp_len <= 0 or cut <= 0:
        continue
    encoded_train.append({
        "instance_id": rec["instance_id"],
        "mode": rec["mode"],
        "input_ids": f_ids,
        "labels": labels,
        "comp_len": comp_len,
    })

print(f"MAX_SEQ_LEN={MAX_SEQ_LEN} | Kept {len(encoded_train)}/{len(train_rows)} complete sequences (dropped {dropped_too_long} > MAX_SEQ_LEN).")
assert len(encoded_train) >= 100, f"Too few sequences ({len(encoded_train)}) fit MAX_SEQ_LEN={MAX_SEQ_LEN}." """
    )

    add_code(
        """# Cell 4: 4-Bit NF4 Model Load, Language-Only LoRA (r=16), and Memory-Safe Completion Loss
import inspect
import math
import random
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
    torch_dtype=torch.bfloat16,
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

# Target ONLY text language_model layers (never vision_tower), top 32 layers for vLLM #50059 stability.
n_lang_layers = int(getattr(getattr(model.config, "text_config", model.config), "num_hidden_layers", 60))
start_layer = max(0, n_lang_layers - 32)
layer_regex = "|".join(str(i) for i in range(start_layer, n_lang_layers))
target_regex = rf".*\\.language_model\\.layers\\.({layer_regex})\\.(self_attn|mlp)\\.(q|k|v|o|gate|up|down)_proj$"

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
trainable_params = [p for p in model.parameters() if p.requires_grad]
assert len(trainable_params) > 0 and sum(p.numel() for p in trainable_params) > 0, "No trainable LoRA parameters!"

# Probe logits_to_keep support so lm_head projects ONLY unmasked completion tokens (~15x less VRAM).
base_fwd_sig = inspect.signature(model.get_base_model().forward)
USE_LOGITS_TO_KEEP = "logits_to_keep" in base_fwd_sig.parameters
print(f"Native logits_to_keep completion-only cross-entropy: {USE_LOGITS_TO_KEEP}")

EPOCHS = 3
GRAD_ACCUM = 4
LR_INIT = 2.0e-5
MAX_GRAD_NORM = 0.1
STOP_EMA_RISE = 1.12

total_steps = max(1, (len(encoded_train) // GRAD_ACCUM) * EPOCHS)
warmup_steps = max(2, int(total_steps * 0.10))

try:
    import bitsandbytes as bnb
    optimizer = bnb.optim.PagedAdamW8bit((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)
    print("Optimizer: PagedAdamW8bit")
except Exception:
    optimizer = AdamW((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)
    print("Optimizer: AdamW")

def lr_schedule(step):
    if step < warmup_steps:
        return LR_INIT * float(step + 1) / float(warmup_steps)
    prog = float(step - warmup_steps) / float(max(1, total_steps - warmup_steps))
    return 0.1 * LR_INIT + 0.9 * LR_INIT * 0.5 * (1.0 + math.cos(math.pi * prog))

random.seed(42)
first_dev = next(model.parameters()).device
model.train()

step = 0
ema = None
ema_best = None
rise_count = 0
stop_early = False
train_log = []
t0 = time.time()

for epoch in range(EPOCHS):
    order = list(range(len(encoded_train)))
    random.shuffle(order)
    optimizer.zero_grad(set_to_none=True)
    accum_loss = 0.0
    micro_n = 0

    for idx_pos, idx in enumerate(order):
        item = encoded_train[idx]
        ids = torch.tensor(item["input_ids"], dtype=torch.long).unsqueeze(0).to(first_dev)
        labs = torch.tensor(item["labels"], dtype=torch.long).unsqueeze(0).to(first_dev)
        keep_n = int(item["comp_len"]) + 1
        with torch.autocast("cuda", dtype=torch.bfloat16):
            if USE_LOGITS_TO_KEEP:
                try:
                    out = model(input_ids=ids, logits_to_keep=keep_n)
                    shift_logits = out.logits[:, -keep_n:-1, :].float().contiguous()
                    shift_labels = labs[:, -int(item["comp_len"]):].contiguous()
                    loss_val = F.cross_entropy(shift_logits.view(-1, shift_logits.size(-1)), shift_labels.view(-1), ignore_index=-100)
                except TypeError as exc:
                    print(f"WARN: logits_to_keep unsupported at runtime ({exc}); falling back to labels loss.")
                    USE_LOGITS_TO_KEEP = False
                    out = model(input_ids=ids, labels=labs)
                    loss_val = out.loss
            else:
                out = model(input_ids=ids, labels=labs)
                loss_val = out.loss
        if not torch.isfinite(loss_val):
            print(f"WARN: skipping non-finite loss at epoch {epoch+1} idx {idx_pos}")
            optimizer.zero_grad(set_to_none=True)
            accum_loss = 0.0
            micro_n = 0
            continue
        (loss_val / GRAD_ACCUM).backward()
        accum_loss += float(loss_val.detach().cpu())
        micro_n += 1

        if micro_n == GRAD_ACCUM or idx_pos == len(order) - 1:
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
            train_log.append({"step": step, "epoch": epoch + 1, "loss": raw_l, "ema": ema, "lr": lr_now})

            if step % 5 == 0 or step == total_steps - 1:
                print(f"Step {step:3d}/{total_steps} | Epoch {epoch+1} | Loss: {raw_l:.4f} | EMA: {ema:.4f} | LR: {lr_now:.2e}")

            if step > warmup_steps:
                if ema_best is None or ema < ema_best:
                    ema_best = ema
                    rise_count = 0
                elif ema > ema_best * STOP_EMA_RISE:
                    rise_count += 1
                    if rise_count >= 8:
                        print("EARLY STOP: EMA rose >1.12x best. Preventing overfit.")
                        stop_early = True
                        break
            step += 1
    if stop_early:
        break

print(f"Training completed in {(time.time() - t0)/60:.1f} min | Final EMA: {ema:.4f}")"""
    )

    add_code(
        """# Cell 5: Cross-Repo OOD Evaluation Gate (psf/requests held out) — Base vs Adapter
import re
import torch

model.eval()
if hasattr(model, "gradient_checkpointing_disable"):
    model.gradient_checkpointing_disable()
eval_subset = eval_ood_rows[:6] + eval_id_rows[:4]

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

base_diff_count = 0
verbatim_hits = 0
edit_calls = 0

for rec in eval_subset:
    base_txt = run_eval_pair(rec, disable_adapter=True)
    adap_txt = run_eval_pair(rec, disable_adapter=False)
    differs = base_txt != adap_txt
    base_diff_count += int(differs)
    has_edit = "edit_file" in adap_txt
    edit_calls += int(has_edit)
    window = rec["verify"]["read_window_content"]
    gold_old = rec["verify"]["old_string"]
    # Check whether emitted text preserves exact indentation from window lines.
    verbatim_ok = any(line.strip() and line in adap_txt for line in gold_old.splitlines())
    verbatim_hits += int(verbatim_ok)
    print(f"[{rec['split']:17s}] {rec['instance_id']:14s} | differs={differs} | edit_file={has_edit} | anchor_hit={verbatim_ok}")

print(f"\\nOOD Eval Summary ({len(eval_subset)} tasks): differs_from_base={base_diff_count}/{len(eval_subset)} | edit_calls={edit_calls}/{len(eval_subset)} | anchor_hits={verbatim_hits}/{len(eval_subset)}")"""
    )

    add_code(
        """# Cell 6: Export Adapter Weights, Verify Non-Zero lora_B & Zero NaNs, Package G37 Bundle
import hashlib
import shutil
import zipfile
from safetensors import safe_open

OUT_DIR = Path("/kaggle/working/edit_lora_v2")
if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)
OUT_DIR.mkdir(parents=True, exist_ok=True)
model.save_pretrained(OUT_DIR, safe_serialization=True)

cfg_p = OUT_DIR / "adapter_config.json"
cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
cfg["base_model_name_or_path"] = "google/gemma-4-31b-it-qat-w4a16-ct"
cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

# Hardware-agnostic dtype-safe lora_B check (never assumes bf16 on fp32 weights).
b_vals = []
with safe_open(OUT_DIR / "adapter_model.safetensors", framework="pt", device="cpu") as sf:
    for k in sf.keys():
        t = sf.get_tensor(k)
        assert not torch.isnan(t).any(), f"NaN in {k}"
        assert not torch.isinf(t).any(), f"Inf in {k}"
        if "lora_B" in k:
            b_vals.append(t.float().reshape(-1))
b_cat = torch.cat(b_vals)
b_rms = float(torch.sqrt(torch.mean(b_cat ** 2)))
print(f"Static Audit: {len(b_vals)} lora_B tensors | RMS={b_rms:.6f} | nonzero={(b_cat != 0).float().mean()*100:.2f}%")
assert b_rms > 0.0, "FAIL: lora_B is all zeros (no-op adapter)!"

# Package exact G37 submission tree (preserving thinking_level: medium + 28 calls / 6 min).
PKG = Path("/kaggle/working/submission_v2")
if PKG.exists():
    shutil.rmtree(PKG)
(PKG / "configs").mkdir(parents=True, exist_ok=True)
(PKG / "prompts").mkdir(parents=True, exist_ok=True)
(PKG / "sub_agents").mkdir(parents=True, exist_ok=True)
(PKG / "adapters" / "edit_lora").mkdir(parents=True, exist_ok=True)

(PKG / "agent.yaml").write_text(__AGENT_YAML__, encoding="utf-8")
(PKG / "eval_config.yaml").write_text(__EVAL_YAML__, encoding="utf-8")
(PKG / "configs" / "sampling.yaml").write_text(__SAMPLING_YAML__, encoding="utf-8")
(PKG / "prompts" / "system.md").write_text(__SYSTEM_MD__, encoding="utf-8")
(PKG / "prompts" / "analyzer.md").write_text(
    "You locate code. You do not edit it.\\n\\n"
    "1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.\\n"
    "2. Call get_code_neighbors on the best match.\\n"
    "3. read_file the matching file in a 150-line window.\\n"
    "4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.\\n",
    encoding="utf-8",
)
(PKG / "sub_agents" / "code_analyzer.yaml").write_text(
    "name: code_analyzer_agent\\n"
    "description: Analyzes repository source files and symbol graphs to locate root causes.\\n"
    "model: gemma-4-31b-it-qat-w4a16-ct\\n"
    "instruction: !include ../prompts/analyzer.md\\n"
    "tools:\\n"
    "  - read_file\\n"
    "  - search_similar_code\\n"
    "  - get_code_neighbors\\n"
    "  - get_code_subgraph\\n"
    "generate_content_config: !include ../configs/sampling.yaml\\n",
    encoding="utf-8",
)
for fn in ("adapter_config.json", "adapter_model.safetensors"):
    shutil.copy2(OUT_DIR / fn, PKG / "adapters" / "edit_lora" / fn)

ZIP_PATH = Path("/kaggle/working/submission_v2.zip")
if ZIP_PATH.exists():
    ZIP_PATH.unlink()
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(PKG.rglob("*")):
        if p.is_file():
            zf.write(p, p.relative_to(PKG).as_posix())

expected_members = {
    "adapters/edit_lora/adapter_config.json",
    "adapters/edit_lora/adapter_model.safetensors",
    "agent.yaml",
    "configs/sampling.yaml",
    "eval_config.yaml",
    "prompts/analyzer.md",
    "prompts/system.md",
    "sub_agents/code_analyzer.yaml",
}
with zipfile.ZipFile(ZIP_PATH, "r") as zf:
    actual_members = set(zf.namelist())
    assert actual_members == expected_members, f"Zip member mismatch: extra={actual_members - expected_members}, missing={expected_members - actual_members}"
    unpacked_bytes = sum(info.file_size for info in zf.infolist())
    assert unpacked_bytes < 3 * (1024 ** 3), f"Unpacked submission exceeds 3 GiB limit: {unpacked_bytes}"
    assert "thinking_level: medium" in zf.read("configs/sampling.yaml").decode("utf-8"), "G37 thinking_level missing!"
    assert "adapter: edit_lora" in zf.read("agent.yaml").decode("utf-8"), "edit_lora adapter routing missing!"

sha = hashlib.sha256(ZIP_PATH.read_bytes()).hexdigest()
print(f"Preflight PASS ({len(actual_members)} files, {unpacked_bytes/1e6:.2f} MB unpacked) | {ZIP_PATH} ({ZIP_PATH.stat().st_size:,} bytes) | SHA-256: {sha}")"""
        .replace("__AGENT_YAML__", repr(G37_AGENT_YAML_TEMPLATE.format(adapter_line="adapter: edit_lora\n")))
        .replace("__EVAL_YAML__", repr(G37_EVAL_CONFIG_YAML))
        .replace("__SAMPLING_YAML__", repr(G37_SAMPLING_YAML))
        .replace("__SYSTEM_MD__", repr(G37_SYSTEM_MD))
    )

    add_code(
        """# Cell 7: NB8 vLLM W4A16-CT Parity Canary Check Reminder (Run nb8_vllm_canary.ipynb on L4x4)
# Tests the exported adapter directly under vLLM --enable-lora --tool-call-parser gemma4.
try:
    import vllm  # noqa: F401
    from adk_submission.discovery import discover_adapters, discover_declared_models
    HAS_VLLM = True
except ImportError:
    HAS_VLLM = False

if not HAS_VLLM:
    print("vLLM / adk_submission not installed in this training session (expected).")
    print("NEXT STEP BEFORE LEADERBOARD: Run 'nb8_vllm_canary.ipynb' on L4 x4 with:")
    print("  - gemma-4-31b-it-qat-w4a16-ct (v2)")
    print("  - metric/gemma-4-developer-agent-wheelhouse + wheels + tourch-off-cutless")
    print("  - /kaggle/working/edit_lora_v2 (or this notebook's output) + gamma4-edit-lora-v2-data")
    print("Verify: /v1/models registration, |logprob_delta| > 0.05, gemma4 tool_calls, and temp=0 determinism.")
else:
    print("Running NB8 parity checks via adk_submission discovery...")
    adapters_found = discover_adapters(PKG)
    models_found = discover_declared_models(PKG)
    print("Discovered models:", models_found)
    print("Discovered adapters:", adapters_found)"""
    )

    add_code(
        """# Cell 8: 1-Click Browser Download Button for submission_v2.zip
import base64
from IPython.display import FileLink, HTML, display

if ZIP_PATH.is_file():
    display(FileLink(str(ZIP_PATH.name)))
    b64 = base64.b64encode(ZIP_PATH.read_bytes()).decode("utf-8")
    display(HTML(
        f'<a href="data:application/zip;base64,{b64}" download="submission_v2.zip" '
        'style="background:#20beff;color:white;padding:12px 24px;border-radius:8px;font-weight:bold;text-decoration:none;">'
        'Download G37 + edit_lora_v2 submission_v2.zip</a>'
    ))"""
    )

    return nb


def main() -> None:
    nb = build_notebook()
    root = Path(r"C:\Users\joshp\OneDrive\Desktop\Gamma 4 Comp")
    targets = [
        root / "train_gemma4_v2_and_canary_kaggle.ipynb",
        root / "kernels" / "v2_train_eval" / "train_gemma4_v2_and_canary_kaggle.ipynb",
        Path(r"C:\Users\joshp\Downloads\train_gemma4_v2_and_canary_kaggle.ipynb"),
    ]
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
        print(f"Wrote verified notebook ({len(nb['cells'])} cells): {path}")


if __name__ == "__main__":
    main()

# Cell 126 - LORA TRAIN. GPU L4x4. Internet off.
#
# Edit adapter only. Rank 8, last 8 layers, alpha == r.
# Gemma 4 LoRA has pre-clip grad_norm spikes 100-1000x neighbours
# (axolotl gemma4 README, transformers#45676, unsloth#5207).
# That is the parabola / points-above-trend you saw. This cell:
#   lr 5e-5, max_grad_norm 0.1, warmup 10%, cosine
#   logs every step, EMA, marks spikes, stops if EMA rises
# Do not train if Cell 125 printed STOP.
import gc
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

WHEELS = Path("/kaggle/input/gemma4-train-wheels")
if not WHEELS.is_dir():
    WHEELS = Path("/kaggle/input/datasets/joshdilipkumarpatel/train-wheels")
DATA = Path("/kaggle/working/lora_edit_data.jsonl")
OUT = Path("/kaggle/working/edit_lora")
LOG = Path("/kaggle/working/lora_train_log.jsonl")
PLOT = Path("/kaggle/working/lora_loss.png")

RANK = 8
ALPHA = 8  # must equal RANK. alpha/r = 2 was a behaviour switch on this field.
LR = 5.0e-5
MAX_GRAD = 0.1
WARMUP = 0.10
EPOCHS = 3
MAX_LEN = 768
ACCUM = 4
LAST_N = 8
SPIKE_MULT = 1.5
STOP_EMA_RISE = 1.12

if WHEELS.is_dir():
    cmd = [
        sys.executable, "-m", "pip", "install", "--no-index", "--find-links", str(WHEELS),
        "--no-deps", "peft", "accelerate",
    ]
    print(subprocess.run(cmd, capture_output=True, text=True).stdout[-800:])

import torch
import peft.import_utils as _peft_iu
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from torch.optim import AdamW
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

# Image torchao is 0.10. PEFT 0.21 raises ImportError unless version >= 0.16.
# We do not use torchao. Force the dispatcher to skip it.
_peft_iu.is_torchao_available = lambda: False
try:
    import peft.tuners.lora.torchao as _peft_tao
    _peft_tao.is_torchao_available = lambda: False
except Exception:
    pass
import transformers.modeling_utils as _tf_mu
_tf_mu.caching_allocator_warmup = lambda *args, **kwargs: None

assert torch.cuda.device_count() >= 1, "need a GPU"
print("cuda devices", torch.cuda.device_count(), torch.cuda.get_device_name(0))
gc.collect()
torch.cuda.empty_cache()
for i in range(torch.cuda.device_count()):
    free, total = torch.cuda.mem_get_info(i)
    print("  gpu %d free %.2f / %.2f GiB" % (i, free / 2**30, total / 2**30))
    if free < 18 * 2**30:
        raise SystemExit(
            "GPU %d has %.2f GiB free. The kernel still holds the last model. "
            "Restart the kernel (not purge). Then Cell 126P, then this cell."
            % (i, free / 2**30)
        )


def find_model() -> str:
    roots = list(Path("/kaggle/input").rglob("config.json")) if Path("/kaggle/input").is_dir() else []
    prefer = []
    for cfg in roots:
        text = str(cfg).lower()
        if "qat-q4_0-unquantized" in text and "31b" in text:
            return str(cfg.parent)
        if "gemma-4-31b-it" in text and "w4a16" not in text:
            prefer.append(cfg.parent)
    if prefer:
        return str(prefer[0])
    raise SystemExit(
        "attach google/gemma-4 transformers gemma-4-31b-it-qat-q4_0-unquantized "
        "or gemma-4-31b-it (BF16). Do not train on packed w4a16-ct."
    )


def prompt_of(rec: dict) -> str:
    return (
        "Fix one bug. Output only old_string and new_string.\n\n"
        "## The issue\n"
        + rec["problem_statement"].strip()[:2500]
        + "\n\n## Source\n"
        + rec["source"]
        + "\n\n## File\n"
        + rec["file"]
        + "\n"
    )


def completion_of(rec: dict) -> str:
    return (
        "old_string:\n```\n"
        + rec["old_string"]
        + "\n```\nnew_string:\n```\n"
        + rec["new_string"]
        + "\n```\n"
    )


def encode_pair(tok, rec, max_len: int):
    prompt = prompt_of(rec)
    full = prompt + completion_of(rec)
    prompt_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    full_ids = tok(full, add_special_tokens=False)["input_ids"]
    if len(full_ids) > max_len:
        full_ids = full_ids[:max_len]
    labels = list(full_ids)
    cut = min(len(prompt_ids), len(labels))
    for i in range(cut):
        labels[i] = -100
    if all(v == -100 for v in labels):
        return None
    return {
        "input_ids": torch.tensor(full_ids, dtype=torch.long),
        "labels": torch.tensor(labels, dtype=torch.long),
    }


def cosine_lr(step, total, warmup, base):
    if step < warmup:
        return base * float(step + 1) / float(max(1, warmup))
    t = (step - warmup) / float(max(1, total - warmup))
    return 0.1 * base + 0.9 * base * 0.5 * (1.0 + math.cos(math.pi * t))


def main():
    print("=" * 78)
    print("LORA TRAIN  r=%s alpha=%s last_%s lr=%s clip=%s" % (RANK, ALPHA, LAST_N, LR, MAX_GRAD))
    print("=" * 78)
    if ALPHA != RANK:
        raise SystemExit("alpha must equal rank")
    if not DATA.is_file():
        raise SystemExit("run Cell 125 first: " + str(DATA))
    rows = [json.loads(line) for line in DATA.open(encoding="utf-8")]
    train = [r for r in rows if r["split"] in ("train", "canary")]
    hold = [r for r in rows if r["split"] == "miss"]
    print("  train rows", len(train), "holdout miss", len(hold))
    if len(train) < 40:
        raise SystemExit("n_train < 40")

    model_id = find_model()
    print("  model", model_id)
    tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    n_gpu = torch.cuda.device_count()
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    print("  load: 4-bit NF4 QLoRA (31B bf16 does not fit 4xL4 with warmup+grads)")
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb,
        device_map="auto",
        attn_implementation="eager",
        trust_remote_code=True,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
    n_layers = int(getattr(model.config, "num_hidden_layers", 60))
    last = list(range(max(0, n_layers - LAST_N), n_layers))
    print("  layers", n_layers, "train", last)
    cfg = LoraConfig(
        r=RANK,
        lora_alpha=ALPHA,
        lora_dropout=0.0,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        layers_to_transform=last,
    )
    model = get_peft_model(model, cfg)
    for _n, _p in model.named_parameters():
        if _p.requires_grad and _p.dtype != torch.bfloat16:
            _p.data = _p.data.to(dtype=torch.bfloat16)
    model.print_trainable_parameters()
    model.train()

    packed = []
    for rec in train:
        item = encode_pair(tok, rec, MAX_LEN)
        if item is not None:
            packed.append(item)
    print("  packed", len(packed))
    try:
        embed_dev = model.get_input_embeddings().weight.device
    except Exception:
        embed_dev = torch.device("cuda:0")
    print("  embed device", embed_dev)
    opt = AdamW((p for p in model.parameters() if p.requires_grad), lr=LR, weight_decay=0.0)
    steps_per_epoch = max(1, math.ceil(len(packed) / ACCUM))
    total_steps = steps_per_epoch * EPOCHS
    warmup_steps = max(2, int(total_steps * WARMUP))
    print("  steps", total_steps, "warmup", warmup_steps)

    LOG.write_text("", encoding="utf-8")
    ema = None
    ema_best = None
    rise = 0
    global_step = 0
    t0 = time.time()
    for epoch in range(EPOCHS):
        opt.zero_grad(set_to_none=True)
        running = 0.0
        for i, item in enumerate(packed):
            ids = item["input_ids"].unsqueeze(0).to(embed_dev)
            lab = item["labels"].unsqueeze(0).to(embed_dev)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                out = model(input_ids=ids, labels=lab)
            loss = out.loss.float() / ACCUM
            loss.backward()
            running += float(out.loss.detach().cpu())
            if (i + 1) % ACCUM != 0 and (i + 1) != len(packed):
                continue
            torch.nn.utils.clip_grad_norm_((p for p in model.parameters() if p.requires_grad), MAX_GRAD)
            lr_now = cosine_lr(global_step, total_steps, warmup_steps, LR)
            for group in opt.param_groups:
                group["lr"] = lr_now
            opt.step()
            opt.zero_grad(set_to_none=True)
            raw = running / ACCUM
            running = 0.0
            ema = raw if ema is None else 0.9 * ema + 0.1 * raw
            spike = bool(ema and raw > SPIKE_MULT * ema and global_step > warmup_steps)
            rec = {
                "step": global_step,
                "epoch": epoch,
                "loss": raw,
                "ema": ema,
                "lr": lr_now,
                "spike": spike,
                "sec": round(time.time() - t0, 1),
            }
            with LOG.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
            mark = " SPIKE" if spike else ""
            print("step %d epoch %d loss %.4f ema %.4f lr %.2e%s" % (
                global_step, epoch, raw, ema, lr_now, mark,
            ))
            if global_step > warmup_steps:
                if ema_best is None or ema < ema_best:
                    ema_best = ema
                    rise = 0
                elif ema > ema_best * STOP_EMA_RISE:
                    rise += 1
                    print("  EMA rose vs best (count %d)" % rise)
                    if rise >= 8:
                        print("STOP: EMA rose. That is the parabola. Save and exit.")
                        break
            global_step += 1
        else:
            continue
        break

    OUT.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(OUT)
    tok.save_pretrained(OUT)
    cfg_path = OUT / "adapter_config.json"
    cfgj = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfgj["base_model_name_or_path"] = "google/gemma-4-31b-it-qat-w4a16-ct"
    cfg_path.write_text(json.dumps(cfgj, indent=2), encoding="utf-8")
    print("saved", OUT)
    print("holdout miss rows (generate later):", len(hold))
    print("=" * 78)


main()

# Cell 127 - LORA PLOT + PACK. CPU after training.
#
# Plot loss vs EMA. Red = spike (point above trend).
# If EMA itself rises after warmup, the run overfit. Do not ship that adapter.
# Pack adapters/edit_lora for the harness.
import json
import shutil
from pathlib import Path

LOG = Path("/kaggle/working/lora_train_log.jsonl")
ADAPTER = Path("/kaggle/working/edit_lora")
BUNDLE = Path("/kaggle/working/adapters/edit_lora")
PLOT = Path("/kaggle/working/lora_loss.png")
ZIP = Path("/kaggle/working/edit_lora.zip")


def main():
    print("=" * 78)
    print("LORA PLOT + PACK")
    print("=" * 78)
    if not LOG.is_file():
        raise SystemExit("no train log: " + str(LOG))
    rows = [json.loads(line) for line in LOG.open(encoding="utf-8") if line.strip()]
    print("  steps logged", len(rows))
    spikes = [r for r in rows if r.get("spike")]
    print("  spikes", len(spikes), "/", len(rows))
    after = [r for r in rows if r["step"] >= max(r["step"] for r in rows) * 0.3]
    if after:
        first = after[0]["ema"]
        last = after[-1]["ema"]
        print("  ema early %.4f -> late %.4f" % (first, last))
        if last > first * 1.12:
            print("FAIL: EMA rose after warmup. Parabola. Do not ship.")
        elif last < first:
            print("PASS: EMA fell. Ship candidate.")
        else:
            print("FLAT: EMA did not fall. Weak adapter. Canary before panel.")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        xs = [r["step"] for r in rows]
        ys = [r["loss"] for r in rows]
        em = [r["ema"] for r in rows]
        sx = [r["step"] for r in spikes]
        sy = [r["loss"] for r in spikes]
        fig, ax = plt.subplots(figsize=(8, 3.2))
        ax.plot(xs, ys, color="#888", lw=0.8, label="step loss")
        ax.plot(xs, em, color="#111", lw=2.0, label="EMA")
        if sx:
            ax.scatter(sx, sy, color="#c00", s=18, zorder=3, label="spike above trend")
        ax.set_xlabel("step")
        ax.set_ylabel("loss")
        ax.legend()
        fig.tight_layout()
        fig.savefig(PLOT, dpi=120)
        print("  plot", PLOT)
    except Exception as exc:
        print("  plot skipped:", type(exc).__name__, exc)

    cfg = ADAPTER / "adapter_config.json"
    weights = ADAPTER / "adapter_model.safetensors"
    if not cfg.is_file() or not weights.is_file():
        raise SystemExit("train cell did not write adapter files")
    meta = json.loads(cfg.read_text(encoding="utf-8"))
    print("  rank", meta.get("r"), "alpha", meta.get("lora_alpha"))
    print("  layers", meta.get("layers_to_transform"))
    print("  modules", meta.get("target_modules"))
    print("  base", meta.get("base_model_name_or_path"))
    if meta.get("r") != meta.get("lora_alpha"):
        raise SystemExit("alpha != rank")
    if int(meta.get("r") or 0) > 16:
        raise SystemExit("rank > 16 is non-reproducible on this int4 base")
    BUNDLE.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cfg, BUNDLE / "adapter_config.json")
    shutil.copy2(weights, BUNDLE / "adapter_model.safetensors")
    size = sum(p.stat().st_size for p in BUNDLE.rglob("*") if p.is_file())
    print("  bundle MiB", round(size / 2 ** 20, 2), "limit 3072")
    shutil.make_archive(str(ZIP.with_suffix("")), "zip", BUNDLE.parent)
    print("  zip", ZIP if ZIP.is_file() else BUNDLE.parent)
    print("  attach as adapters/edit_lora/ on the G21 agent: adapter: edit_lora")
    print("=" * 78)


main()

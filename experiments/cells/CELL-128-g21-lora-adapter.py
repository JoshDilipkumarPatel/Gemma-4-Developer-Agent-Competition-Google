# Cell 128 - G21-LORA. Last writer before Cell 67B.
#
# Cell 124 wrote G21 with no adapter key. This cell adds adapter: edit_lora
# on the root LlmAgent. It does not rewrite the prompt, the skill, or the budget.
# Files must already sit in adapters/edit_lora/ from Cell 123 (before Cell 46).
from pathlib import Path

AGENT_DIR = Path("/kaggle/working/submission")
YAML = AGENT_DIR / "agent.yaml"
ADAPTER = AGENT_DIR / "adapters" / "edit_lora"
MODEL_LINE = "model: gemma-4-31b-it-qat-w4a16-ct\n"
ADAPTER_LINE = "adapter: edit_lora\n"


def main():
    print("=" * 78)
    print("G21-LORA  same G21 tree, adapter on the root agent")
    print("=" * 78)
    if not YAML.is_file():
        raise SystemExit("run Cell 124 first")
    text = YAML.read_text(encoding="utf-8")
    if "skills:" not in text:
        raise SystemExit("agent.yaml has no skills:. Run Cell 124 first.")
    if "sub_agents:" in text:
        raise SystemExit("agent.yaml still has sub_agents. Run Cell 124 first.")
    if MODEL_LINE not in text:
        raise SystemExit("model line missing")
    cfg = ADAPTER / "adapter_config.json"
    weights = ADAPTER / "adapter_model.safetensors"
    if not cfg.is_file() or not weights.is_file():
        raise SystemExit(
            "adapters/edit_lora is missing. You skipped Cell 123, or you re-ran Cell 44c. "
            "Restart is not enough: copy the files, then restart the server (Cell 46)."
        )
    if "adapter: edit_lora" not in text:
        text = text.replace(MODEL_LINE, MODEL_LINE + ADAPTER_LINE, 1)
        YAML.write_text(text, encoding="utf-8")
    written = YAML.read_text(encoding="utf-8")
    if "adapter: edit_lora" not in written:
        raise SystemExit("failed to write adapter: edit_lora")
    if written.count("adapter:") != 1:
        raise SystemExit("unexpected adapter keys")
    print(written.rstrip())
    print()
    print("ARM: G21-LORA")
    print("adapter: edit_lora")
    print("budget is 4.5 minutes")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Do not re-run Cell 87.")
    print("=" * 78)


main()

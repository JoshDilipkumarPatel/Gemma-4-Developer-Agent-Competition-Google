# Gemma 4 Developer Agent — Competition Engineering Repo

End-to-end agent architecture, runtime code locator (`content-scout`), dataset builder, vLLM canary harness, and LoRA training/evaluation pipeline for **Google — The Gemma 4 Developer Agent Competition** (`gemma-4-developer-agent`).

> **Full Technical Writeup**: See [`docs/WRITEUP.md`](docs/WRITEUP.md) for the complete architectural breakdown, ablation tables, instrument diagnostics, LoRA canary gates, and postmortem.

## Key Results (Legitimate Agent Pipeline)

| Submission | Ref | Architecture & Key Change | Public Score |
| :--- | :---: | :--- | :---: |
| `G37` (Best Scored) | `58622886` | Base `gemma-4-31b-it-qat-w4a16-ct`, 28 calls, 6 min, `medium` thinking, 6 core tools + `content-scout` | **0.17** |
| `G39` | `59016850` | `G37` + global `edit_lora` (`r=16`, 1,198 tensors) | 0.15 |
| `b3_public_prompt_base_6m` | `59165822` | Public `system.md` (6m/28c) + `V3+` `content-scout` (`R@3=88.6%`) + base model | 0.13 |
| `G38` | `58710042` | `G37` body + 1024 token budget, temp 1.0, 6 core tools | 0.12 |
| `G40 v2` | `59097616` | `G37` + global `edit_lora_v2` (`11/12` NB8 `edit_file`) | 0.10 |
| `G41` (`b2_d3g6_critic_lora_6m`) | `59267186` | `SequentialAgent`: Base `locate` (`V3+` `content-scout`) -> isolated `edit_lora_v2` -> Base `critic` | *Submitted Dec 2 (`PENDING` at close)* |

## Unified Repository Structure

```text
├── configs/             # Historical arm YAML configs and prompt snapshots (g23–g38)
├── docs/                # Technical writeup, handbook, dataset audit, and historical evidence
│   ├── WRITEUP.md       # Full competition writeup & engineering postmortem
│   ├── HANDBOOK.md      # Engineering handbook & experiment notes
│   ├── DATASET-REVIEW.md# SFT dataset design & invariant audit
│   └── history/         # Archived evidence, figures, and earlier writeup drafts
├── experiments/         # Historical arm notebooks (arms/) and experiment cell scripts (cells/)
├── kernels/             # Kaggle/Colab kernel scripts, notebooks, and metadata
├── mle_pipeline/        # Core Python pipeline: contracts, locator, arm_builder, dataset_builder
├── notebooks/           # Consolidated Kaggle & Colab notebooks (including archive/)
├── tests/               # Pytest suite (test_mle_pipeline.py, test_arm_builder.py)
└── tools/               # Standalone retrieval benchmarks, miss analysis, and preflight auditors
```

*(Large local datasets, `.safetensors` LoRA weights, and `.zip` submission bundles under `data/` and `submissions/` are excluded via `.gitignore`.)*

## Quickstart

```bash
pip install -r requirements.txt
pytest tests/test_mle_pipeline.py tests/test_arm_builder.py -q
```

Build and validate a submission bundle locally:

```python
from pathlib import Path
from mle_pipeline.arm_builder import PRESET_ARMS, materialize_arm_bundle, validate_arm_bundle

spec = PRESET_ARMS["b2_d3g6_critic_lora_6m"]
out_dir = Path("build_local")
meta = materialize_arm_bundle(
    spec=spec,
    output_dir=out_dir,
    adapter_source_dir=Path("data/gamma4-edit-lora-v2"),
    zip_output_path=Path("submissions/submission.zip"),
)
validate_arm_bundle(out_dir, spec)
```

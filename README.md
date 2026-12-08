# Gemma 4 Developer Agent — Competition Engineering Repo

End-to-end SWE agent architecture, two-stage AST/BM25 code locator (`content-scout`), snapshot-grounded SFT dataset builder, vLLM canary harness, and LoRA isolation pipeline for [**Google — The Gemma 4 Developer Agent Competition**](https://www.kaggle.com/competitions/gemma-4-developer-agent) (`gemma-4-developer-agent`).

![Local screen vs Leaderboard divergence](docs/assets/card.png)

> **Read the Full Technical Postmortem**: [`docs/WRITEUP.md`](docs/WRITEUP.md) (also submitted to the [Kaggle Paper Track](https://kaggle.com/competitions/gemma-4-developer-agent-paper/writeups/new-writeup-1794504315123)) covers our four measurement-instrument discoveries, retrieval and prompt ablations, the LoRA canary-vs-loop paradox, architectural LoRA isolation (`G41`), and a technical discussion in conversation with [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor).
>
> **Interactive Architecture & 3D Codebase Atlas (Live)**: [Interactive Architecture Diagram](https://joshdilipkumarpatel.github.io/Gemma-4-Developer-Agent-Competition-Google/) · [3D Atlas & Radial Dependency Map](https://joshdilipkumarpatel.github.io/Gemma-4-Developer-Agent-Competition-Google/atlas.html)

## Key Engineering Findings

- **Single-Call AST/BM25 Code Locator ([`mle_pipeline/locate_script.py`](mle_pipeline/locate_script.py))**: Two-stage file + AST symbol-block BM25 retriever achieving **`Recall@1 = 65.7%`**, **`Recall@3 = 88.6%`**, **`Recall@5 = 97.1%`**, and **`Window@3 = 68.6%`** in `~1.1 KB` compact output.
- **Architectural LoRA Isolation ([`mle_pipeline/arm_builder.py`](mle_pipeline/arm_builder.py))**: Scoping `edit_lora_v2` exclusively to the `edit` stage of a 3-stage `SequentialAgent` (`Base locate → edit_lora_v2 → Base critic`) preserved `11/12` canary edit execution while cutting `<|tool_call>` leaks by **82%**, `FileEditError >= 2` loops by **93%**, and per-call latency by **39.2%**.
- **Measurement-First Harness Debugging**: Caught and fixed 4 silent evaluator bugs (Python 3.13 shims, line-offset diff grading, `.adk_exec_*.py` retriever pollution, and an unescaped backslash in embedded `locate.py`).
- **Contract-Tested Pipeline ([`tests/`](tests/))**: 24 unit & invariant tests verifying locator compilation/ranking, protected-path filtering, verbatim `old_string` uniqueness, and submission bundle packaging.

## Architecture Evolution

| Milestone | Arm / Spec | Core Architectural Change | Behavioral / Diagnostic Signal |
| :--- | :--- | :--- | :--- |
| **Base + Discipline** | `G37` | Base `gemma-4-31b-it-qat-w4a16-ct`, 6 core tools, `content-scout`, 28 calls / 6 min, `medium` thinking | Strongest single-agent base baseline; stripping priors (`b3_public_prompt_base_6m`) degraded resolution |
| **Raw-Patch LoRA** | `G39` | `G37` + global `edit_lora` (`r=16`, 1,198 tensors) | Under-triggered (`0/12` `edit_file` in NB8 canary) |
| **Verbatim SFT LoRA (Global)** | `G40` | `G37` + global `edit_lora_v2` (snapshot-grounded verbatim SFT) | `11/12` NB8 canary, but `28/35` tool-call leaks & `14/35` edit loops globally |
| **Isolated LoRA (Final)** | `G41` (`b2_d3g6_critic_lora_6m`) | `SequentialAgent`: Base `locate` (`V3+` `content-scout`) → isolated `edit_lora_v2` → Base `critic` | `-82%` leaks, `-93%` edit loops, `-39.2%` latency/call (`8/35` cohort resolved) |

*(Final Kaggle leaderboard standings will be added once evaluation finishes.)*

## Repository Structure

```text
├── configs/             # Historical arm YAML configs and prompt snapshots (g23–g38)
├── docs/                # Technical writeup, visual assets, handbook, and historical evidence
│   ├── WRITEUP.md       # Full competition writeup & engineering postmortem
│   ├── assets/          # High-res figures embedded in WRITEUP.md and README.md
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

*(Large local datasets, `.safetensors` LoRA weights, and `.zip` submission bundles under `data/` and `submissions/` are excluded via [`.gitignore`](.gitignore).)*

## Quickstart

```bash
pip install -r requirements.txt
python -m pytest tests/test_mle_pipeline.py tests/test_arm_builder.py -q
```

Build and validate a base-model submission bundle locally (no external weights required):

```python
from pathlib import Path
from mle_pipeline.arm_builder import PRESET_ARMS, materialize_arm_bundle, validate_arm_bundle

spec = PRESET_ARMS["b3_public_prompt_base_6m"]
out_dir = Path("build_local")
meta = materialize_arm_bundle(
    spec=spec,
    output_dir=out_dir,
    adapter_source_dir=None,  # Or pass Path("data/gamma4-edit-lora-v2") for b2_d3g6_critic_lora_6m
    zip_output_path=Path("submissions/submission.zip"),
)
validate_arm_bundle(out_dir, spec)
```

## License

Released under the [MIT License](LICENSE).

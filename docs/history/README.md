# submission/

| Directory | Contents |
|---|---|
| [current/](current/) | Your `gemma4dev-submission` bundle, as extracted from the Kaggle dataset: `agent.yaml`, `eval_config.yaml`, `configs/sampling.yaml`, 5 prompts, 4 sub-agents |
| [fixes/](fixes/) | Staged corrections — upload these over the matching paths in the Kaggle dataset (I can only read your datasets, not write to them) |
| [reference/](reference/) | The competition's official `sample_submission`, pulled from the competition data |

**Three defects found in `current/`:** `thinking_level` must be removed; `max_output_tokens`/`thinking_budget` should be 16384/4096 (not 8192/2048); `sub_agents/code_analyzer.yaml` is defined but never referenced. Details in [../docs/competition/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md](../docs/competition/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md).

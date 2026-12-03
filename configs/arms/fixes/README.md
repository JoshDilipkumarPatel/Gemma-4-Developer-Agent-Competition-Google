# Submission fixes for gemma4dev-submission

Staged in your workspace because I can only read your Kaggle datasets, not write to them.
Upload these over the matching paths in the `joshdilipkumarpatel/gemma4dev-submission` dataset.

| File | Change | Why |
|---|---|---|
| `sampling.yaml` | removed `thinking_level`; `max_output_tokens` 8192 -> 16384 | Organizer's own notebook says thinking_level must be omitted ("mapped to OpenAI reasoning_effort by LiteLLM"). 16384 matches the official reference; revert if the smaller cap was deliberate. |
| `eval_config.yaml` | unchanged values, documented | Your system prompt says "at most 20 tool calls and 8 minutes" but this file says 30 calls / 5 minutes. The harness enforces the file. Align the prompt text to whichever pair you choose. |

Full review: [../ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md](../../docs/competition/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md)

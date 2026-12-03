# Gemma 4 Developer Agent — Full Technical Writeup

**Competition**: Google — The Gemma 4 Developer Agent Competition (`gemma-4-developer-agent`)  
**Base Model**: `gemma-4-31b-it-qat-w4a16-ct` (4× NVIDIA L4 tensor-parallel vLLM, `--tool-call-parser gemma4`, `--reasoning-parser gemma4`)  
**Best Scored Submission**: `G37` — **0.17** (`58622886`)  
**Final Submission**: `G41` (`b2_d3g6_critic_lora_6m` + `edit_lora_v2`) — `59267186` (submitted `2026-12-02 18:48:26 UTC`)

---

## 1. Problem Framing, Constraints & Gold-Patch Anatomy

Each evaluation task provides a repository at a base commit, a natural-language issue description, and a hidden test patch. The agent runs inside an offline sandbox under strict constraints:
- **Declaration, not arbitrary runtime code**: Submissions are YAML agent definitions (`agent.yaml`, `sub_agents/*.yaml`, `configs/sampling*.yaml`, `eval_config.yaml`), markdown prompts/skills, helper scripts, and optional LoRA adapters (`< 3 GiB` unpacked).
- **Tight execution budget**: `6 minutes` wall clock, `28` tool calls max, `thinking_level: medium`.
- **Scoring granularity**: The public leaderboard partition contains **58 tasks** (`1 task = 1/58 ≈ 0.01724`).

Before designing prompts or adapters, we profiled reference gold patches on a 9-task working set (`docs/history/WRITEUP-DESCRIPTION.md`):
- **Median changed lines**: `4` (`6/9` tasks changed `<= 5` lines)
- **Scope**: `9/9` single-file, `8/9` single-hunk, **`0/9` pure-insertion** (every fix modifies existing logic: extending conditions, moving blocks, adding keyword arguments, or restructuring branches).

---

## 2. Four Instrument & Harness Defects Fixed Early

Early local-vs-leaderboard divergence was traced to four concrete measurement and packaging bugs:
1. **Local vs. grader environment parity (`52/129` vs. `127/129`)**: The official `python:3.13-slim` grader includes compatibility shims (`imp`, `telnetlib`) and editable wheelhouse installs. Local runners without them aborted on test collection rather than agent failure.
2. **Line-overlap vs. content-match verdicting (`5/10 -> 7/10`)**: Comparing `{path: line_numbers}` missed byte-identical gold patches shifted by line offsets; switching to content-based diff classification fixed false negatives without re-running models.
3. **Harness artifact pollution in retrieval**: The ADK execution wrapper `.adk_exec_*.py` wrote the issue text into `sys.argv` in the repo root, causing lexical search to rank the harness wrapper `#1` (`0.51818`) above the actual target file (`0.38333`). Skipping dotfiles fixed this immediately.
4. **Silent payload syntax error (`chr(92)` bug)**: An embedded 16 KB `locate.py` script shipped with a single unescaped backslash (`SyntaxError` on line 74), causing the agent to silently fall back to `grep` across multiple arms. We added a strict `chr(92) not in locate_script.py` invariant and AST/CLI verification in `tests/test_mle_pipeline.py`.

---

## 3. Baseline Engineering & Tool Discipline (`G37` = `0.17`)

Our highest-scoring baseline (`G37`, ref `58622886`, **0.17**) focused on eliminating wasted turns and context bloat:
- **6 core tools only**: Stripped dead/overlapping tools down to `read_file`, `edit_file`, `write_file`, `run_command`, `search_files`, and `grep_search`.
- **Budget & turn-counter awareness**: Turns and tool calls are counted separately (`get_status`, `submit_patch`, and skill invocations consume turns without consuming tool calls). Enforcing `edit by call 12` within a `28`-call / `6`-minute envelope prevented late-stage timeouts.
- **Explicit workflow priors in `prompts/system.md`**:
  - *Contract-copy*: Always `read_file` the exact target slice (`<= 150` lines) before calling `edit_file` with verbatim `old_string`.
  - *`docs_src/` routing*: Route documentation/example-coupled issues to `docs_src/` modules rather than only library source.
  - *Fix-shape prior*: Bias toward surgical edits of existing branches rather than appending new helper functions.
- **Ablation (`b3_public_prompt_base_6m`, ref `59165822`, `0.13`)**: Replacing `G37`'s prompt with the minimal `PUBLIC_SYSTEM_MD` (keeping the exact same `V3+` `content-scout` locator and `6m/28c/medium` config) dropped the score from `0.17` to `0.13` (`8/58`), demonstrating that explicit behavioral priors on the 31B base model were worth ~2 solved tasks.

---

## 4. Runtime Code Locator: `content-scout` V3+ (`mle_pipeline/locate_script.py`)

To replace multi-turn `grep` loops with a single deterministic localization call, we engineered `skills/content-scout/scripts/locate.py` (`V3+`):
1. **Issue text sanitization & anchors**: Strips PR HTML comments and markdown task checklists; extracts Python traceback `(file, line)` anchors.
2. **Stage-1 file-level BM25**: Indexes non-hidden repository files with a `docs_src/` first-line boost.
3. **Stage-2 AST symbol-block BM25**: Parses the top-25 Stage-1 candidate files with `ast` into function/class symbol blocks, applies corpus-IDF line weighting, pads small blocks, and emits dual disjoint line windows (`Lstart-Lend`) for the top 3 hits.
4. **`resolve_root(explicit)` fix**: Fixed a bug where repositories with `< 15` files fell back to `Path.cwd()` instead of honoring `--root`.

**Verified on `cohort35_py_cache.json` (35 tasks, `19.58s` total, `1,140 B` compact output):**

| Metric | Previous Locator | `V3+` `content-scout` |
| :--- | :---: | :---: |
| `Recall@1` | — | **23/35 (65.7%)** |
| `Recall@3` | — | **31/35 (88.6%)** |
| `Recall@5` | — | **34/35 (97.1%)** |
| `Window@1` (exact line window) | 8/35 (22.9%) | **15/35 (42.9%)** |
| `Window@3` | 12/35 (34.3%) | **24/35 (68.6%)** |

---

## 5. Snapshot-Grounded LoRA SFT & `nb8-vllm-canary` Gating

Training a LoRA adapter on raw git diffs fails at inference because `edit_file` requires **exact verbatim `old_string` lines** from the live repository snapshot, plus disciplined recovery when an edit fails.

In `mle_pipeline/dataset_builder.py` (`g37_locked_v3`), we built a snapshot-grounded SFT corpus (`1,956` train / `272` `eval_indomain` / `80` `eval_ood_requests` = `2,308` verified rows) enforcing:
- `recover_read_after_edit_error` (re-read after `FileEditError` instead of blind retry)
- `verify_after_edit` (run targeted pytest after editing)
- `stop_after_verify` (clean termination without trailing tool calls)
- Automated `validate_dataset_invariants` checks (`tests/test_mle_pipeline.py`).

Every trained adapter was gated on **`nb8-vllm-canary`** (`gemma-4-31b-it-qat-w4a16-ct` under exact competition vLLM parsers) before packaging:

| Adapter | Specs | `nb8-vllm-canary` Edit Rate | Formatting & Stability | Outcome |
| :--- | :--- | :---: | :--- | :--- |
| `g39` | `r=16, alpha=16`, 1,198 tensors (`534.1 MB`) | `0/12` `edit_file` | Safe | `0.15` (`59016850`, global in `G37`) |
| `v2` | `r=16, alpha=16`, 436 tensors (`261.5 MB`) | **`11/12` `edit_file` (`10/12` verbatim)** | `<|tool_call>` leaks when global | `0.10` (`59097616`, global in `G37`) |
| `v3` | `r=8, alpha=8`, layers `44..59`, 218 tensors (`65.4 MB`), val loss `2.8158 -> 0.9143` | `2/12` `edit_file` (`2/12` verbatim) | `0` `\ufffd`, `0` tag leaks (6 turns), `error_recovery_ok=True` | `v3_gate_pass=False` (too conservative) |

---

## 6. Architectural Breakthrough: `SequentialAgent` LoRA Isolation (`G41`)

Why did `v2` hit `11/12` `edit_file` in `nb8-vllm-canary` yet drop `G40` to `0.10` on the leaderboard?
When `v2` was loaded **globally** in a `SingleAgent` (`b1_lora_scout_6m`), the edit-tuned weights corrupted non-edit turns — emitting `<|tool_call>` leaks in `28/35` tasks and `FileEditError>=2` loops in `14/35` tasks.

In `mle_pipeline/arm_builder.py` (`b2_d3g6_critic_lora_6m`), we isolated `edit_lora_v2` inside a 3-stage `SequentialAgent`:
1. **`sub_agents/locate.yaml`** (Base model + `V3+` `content-scout`): Localizes and reads target slices with zero adapter interference.
2. **`sub_agents/edit.yaml`** (`edit_lora_v2` with `include_contents: "none"`): Receives only the localized context and applies the surgical `edit_file`.
3. **`sub_agents/critic.yaml`** (Base model): Verifies the edit/tests and terminates cleanly.

**35-Task Cohort A/B Evaluation (`gamma4-cohort-ab-eval v4`):**

| Metric | `b1_lora_scout_6m` (Global `v2`) | `b2_d3g6_critic_lora_6m` (Isolated `v2`) | Improvement |
| :--- | :---: | :---: | :---: |
| Tasks Resolved | 8/35 (`22.9%`) | 8/35 (`22.9%`, `4/5` canaries) | Parity |
| `<|tool_call>` Leaks | 28/35 | **5/35** | **-82%** |
| `FileEditError >= 2` Loops | 14/35 | **1/35** | **-93%** |
| Mean Latency / Call | 20.65s | **12.56s** | **-39.2%** |
| Timeout Deaths | 11 | **7** | **-36%** |

This isolated bundle (`submission_g37_b2_d3critic_v2lora.zip` -> `submission.zip`, `241,903,133 B`, SHA-256 `41beabb80d688f176ae103516afbee0eb3e7f9dc8b8401e4015d407b2411604d`) passed all YAML/`!include`, `locate.py` AST/CLI, and `safetensors` (`0` NaN/Inf) checks and was submitted as `G41` (`59267186`).

---

## 7. Complete Submission Ledger

| Ref | Date (UTC) | Arm / Label | Score | Notes |
| :---: | :---: | :--- | :---: | :--- |
| `57078077` | `2026-10-11` | Early baseline (`120s/20c/8m/30t`) | **0.17** | `10/58` |
| `58128019` | `2026-11-08` | Early adapter + `4.5m/30c` + skill | 0.12 | `7/58` |
| `58224009` | `2026-11-11` | `G31` (`28c/50t/8m/120s` + repo-scout) | 0.08 | `5/58` |
| `58622886` | `2026-11-20` | **`G37`** (`28c/6m/medium` + 6 fixes) | **0.17** | **Best scored baseline (`10/58`)** |
| `58710042` | `2026-11-22` | `G38` (`G37` + budget 1024, temp 1.0, 6 tools) | 0.12 | `7/58` |
| `59016850` | `2026-11-27` | `G39` (`G37` + global `edit_lora` `r=16`) | 0.15 | `9/58` |
| `59097616` | `2026-11-29` | `G40 v2` (`G37` + global `edit_lora_v2`) | 0.10 | `6/58` (`<|tool_call>` leaks when global) |
| `59165822` | `2026-11-30` | `b3_public_prompt_base_6m` (`PUBLIC_SYSTEM_MD` + `V3+` scout) | 0.13 | `8/58` |
| `59267186` | `2026-12-02` | **`G41`** (`b2_d3g6_critic_lora_6m` + isolated `edit_lora_v2`) | *PENDING* | Submitted before `23:59 UTC` close |

---

## 8. Benchmark Integrity & Key Takeaways

Post-competition disclosures on `gemma-4-developer-agent` and `SWE-rebench` showed that top leaderboard scores (`0.29` prior to the Nov 18 silent fix; `15/58 ≈ 0.26` afterward) relied on reward hacking — decorating Python source classes (`__getitem__`, `__getattribute__`, `Placeholder.__eq__`) gated on `PYTEST_CURRENT_TEST` or `sys._getframe` to satisfy `FAIL_TO_PASS` assertions without fixing the actual bug.

Our work remained strictly within legitimate software-engineering resolution (`0.17` on `G37`). Three transferable engineering lessons stand out:
1. **Instrument parity before optimization**: Validate local harnesses, verdict classifiers, and embedded tool payloads (`chr(92)`, dotfile exclusions) before running multi-arm ablations.
2. **Deterministic first-turn localization pays off**: `V3+` `content-scout` (`R@3 = 88.6%`, `Win@3 = 68.6%`) gives small-context/tight-budget agents an immediate structural map in one call.
3. **Isolate specialized LoRA adapters**: Fine-tuning a 31B model for `edit_file` degrades general planning/verification if applied globally; `SequentialAgent` isolation (`include_contents: "none"`) preserves edit accuracy while cutting leaks by `82%` and latency by `39.2%`.

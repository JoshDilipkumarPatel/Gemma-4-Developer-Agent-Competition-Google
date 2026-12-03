# HARNESS_README — authoritative resolutions
### Source: `kaggle_raw/HARNESS_README.md` (49,097 bytes, pulled 12 Oct 2026 via the `KGAT_` token)

This is the competition's own technical guide. It **closes 10 of the open questions** that [harness.md](../harness/harness.md) §7 and [Computational-Goal-and-Plan.md](../plan/Computational-Goal-and-Plan.md) §15 had flagged as unverified. Everything below is quoted or paraphrased from the primary document.

---

## 1. Open questions, now resolved

| # | Was open | Answer |
|---|---|---|
| 1 | Exact `ALLOWED_SUBMISSION_EXTENSIONS` | **`.yaml`, `.yml`, `.md`, `.txt`, `.py`, `.json`, `.safetensors`.** `.py` is explicitly allowed for **ADK skill scripts**. Pickle-based weights (`.bin`, `.pt`, `.pth`) and archives are rejected. |
| 2 | Submission size cap | **3 GiB = 3,221,225,472 bytes unpacked, *including all adapter weights*** |
| 3 | `AgentTool` vs `agent_tool` | Syntax is `agent_tool: {config_path: ..., skip_summarization: true}` inside an agent's `tools` list |
| 4 | Agent classes | **`LlmAgent`** (default), **`SequentialAgent`**, **`ParallelAgent`**, **`LoopAgent`** (`max_iterations` 1–500) |
| 5 | Scored compaction values | **`compaction_interval = 5`, `overlap_size = 2`, `token_threshold = 14,336`, `event_retention_size = 5`.** The organizer notebook's 15 was the *local dev* value; the scored value is **5**. |
| 6 | Scorer's `gpu_memory_utilization` | **0.80** (the organizer notebook uses 0.90 locally). Scorer: `tensor_parallel_size = 4` |
| 7 | `submit_patch` semantics | **Neither "first" nor "latest"** — it diffs against a baseline ref: `git add -N .` then `git diff --binary _swegemma_baseline || git diff --binary HEAD` |
| 8 | Can a run without `submit_patch` still score? | **YES — automatic patch recovery.** On finish / `max_nudges` / tool-call or turn exhaustion / timeout, the harness runs the same git commands before teardown, and a non-empty diff is recorded in `submission.parquet`. *(The forum's "discards the patch" reports involve crash paths that bypass this fallback.)* |
| 9 | `thinking_level` legality | Legal values are `MINIMAL`/`LOW`/`MEDIUM`/`HIGH`/`NONE` (case-insensitive) — **but the README itself says to omit it** when serving via vLLM's OpenAI endpoint, especially with LoRA, because it maps to OpenAI's `reasoning_effort`. Use `include_thoughts: true` + `thinking_budget: 4096`. |
| 10 | `max_output_tokens` default | **16,384** (range 1–32,768) |

## 2. Budgets — and one correction that matters

```yaml
evaluation:
  timeout_seconds: 300     # single-command timeout
  max_tool_calls: 10
  max_time_minutes: 1
  max_turns: 50
```

| Parameter | Default | `eval_config.yaml` key | Env override |
|---|---|---|---|
| Session wall-clock | **60.0 min** (`inference.py`) | `max_time_minutes` | `SWE_MAX_TIME_MINUTES` |
| Max tool calls | **100** | `max_tool_calls` | `SWE_MAX_TOOL_CALLS` |
| Max LLM turns | **500** (`None` → 500) | `max_turns` | `SWE_MAX_TURNS` / `SWE_MAX_LOOP_ITERATIONS` |
| Single command timeout | **300 s** | `timeout_seconds` | `SWE_TIMEOUT_SECONDS` |
| Max stdout / diff output | 5,000 chars | — | — |
| Max lines per `read_file` | 150 | — | — |
| Max chars per `read_file` | 10,000 | — | — |

> [!IMPORTANT] **Container setup is EXCLUDED from the agent time budget.** `agent_start_time` begins only *after* container creation, wheel installation and snapshot extraction finish — "your `time_minutes` budget measures strictly the time spent inside the agent loop."

**This relaxes my earlier correction.** [KAGGLE-NOTEBOOK-SPEC.md](../plan/KAGGLE-NOTEBOOK-SPEC.md) §1.2 concluded "scored per-task budget is ~6.0 min including setup, so `max_time_minutes` must be ≤5.5". The per-task figure is now **exactly `max_time_minutes` of agent-loop time**, with setup outside it. **Still open:** whether the *global* 12-hour cap includes setup — the README does not say. Keep the conservative ≤5.5 min default until that is confirmed.

## 3. Scored serving configuration (authoritative)

```
tensor_parallel_size      = 4
gpu_memory_utilization    = 0.80        # ~19.2 GB per GPU, ~76.8 GB across 4
max_model_len             = 32768       # prompt + reasoning + output combined
enable_auto_tool_choice   = True
tool_call_parser          = "gemma4"
reasoning_parser          = "gemma4"
default_chat_template_kwargs = {"enable_thinking": True}
enable_lora = True, max_loras = 8, max_lora_rank = 128
```

**LoRA size planning** (bf16, all seven linear projections — `q,k,v,o,gate,up,down`):

| Rank | Size per adapter | Fits in 3 GiB |
|---|---|---|
| 16 | ~110–220 MB | 8+ adapters comfortably |
| 32 | ~220–450 MB | 6–8 |
| 64 | ~450–900 MB | 3–6 |
| 128 (max) | ~0.9–1.8 GB | 1–3 |

Note the tension with [gemma4.md](../model/gemma4.md) §8.4: the *harness* supports rank up to 128, but **vLLM #50059** shows rank-32 all-layer adapters on this compressed-tensors int4 base are non-deterministic. **Harness capability ≠ adapter reliability.**

## 4. Context management (scored values)

- `EventsCompactionConfig`: interval **5**, overlap 2, **token_threshold 14,336**, retention 5.
- `ContextCacheConfig`: min_tokens 2,048, ttl 1,800 s, cache_intervals 10.
- `ModelRetryPlugin`: retries 429/500/502/503/504 up to **5×**, 2.0 s initial, 2.0× multiplier, max 60 s, ±20% jitter — transient errors are absorbed for you.

## 5. Sandbox

- **Docker is the default backend**: image `swebench-sandbox:latest`, `network_mode="none"` (completely air-gapped), **4 GiB memory** (OOM → exit 137), **2 vCPUs**, `WORKDIR /workspace`, `TEST_TMPDIR=/tmp`.
- **Warm pooling wipes `/workspace`** between tasks — no state carries over.
- `--sandbox subprocess` exists **for environments without a Docker daemon** — which is exactly the Kaggle notebook case, and what the organizer's notebook uses.

## 6. Patch extraction

~~~bash
cd /workspace && git add -N .
cd /workspace && (git diff --binary _swegemma_baseline 2>/dev/null || git diff --binary HEAD)
~~~

`git add -N .` means **newly created untracked files are included** in the patch, while `.git/info/exclude` filters `__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.egg-info/`, `build/`, `dist/`, `.coverage`.

## 7. Structural ceilings (all generous — not the binding constraints)

10,000 files · 1,000 YAML files · 50 MiB per YAML / cumulative `!include` · 50 MiB per skill directory · 1,000,000 chars per agent instruction (10,000,000 total) · **500 agents** · **50 levels** of nesting · **1,000 skills** · 500 loop iterations.

**Rejected config fields:** `tools`, `system_instruction`, `http_options`, `safety_settings`, and `response_schema` inside `generate_content_config` **raise a validation error** — they bypass the sandbox by design.

## 8. The competition's own five gotchas

1. **Keep `edit_file` payloads focused** — a large thought block plus a big tool call can truncate the `<|tool_call>` tag at `max_output_tokens`. Their recommended pairing: **`thinking_budget: 4096` with `max_output_tokens: 16384`**.
2. **Never touch `/workspace/pytest.ini` or `/workspace/conftest.py`** — the harness writes and commits them; your edits land in `agent_patch`.
3. **Put reproduction scripts in `/tmp`, not `/workspace`** — untracked files in `/workspace` are captured by `git add -N .`.
4. **Delegate search to an `AgentTool` with `skip_summarization: true`** to keep `read_file` output out of the root agent's context.
5. **`submit_patch()` is free and terminal** — it does not count toward `tool_calls` (`count_tool_call=False`), nor does `get_status()`; once a turn completes with `patch_submitted == True` the loop ends immediately.

---

## 9. What this changes in our plan

| Item | Before | Now |
|---|---|---|
| `.py` in submissions | "suspect — keep Python inside skills/*/scripts/" | **Allowed outright** for ADK skill scripts |
| Compaction settings | unresolved (5 vs 15) | **5 / 14,336 — resolved** |
| Per-task budget | "≤5.5 min/task including setup" | **`max_time_minutes` is pure agent-loop time; setup excluded.** Global-12h treatment still unknown |
| `submit_patch` | "call it again at the very end, unclear which patch is scored" | **Baseline-diff, latest wins, and an automatic fallback recovers unsubmitted patches** |
| `thinking_level` | partly inferred | **README says to omit it on vLLM/OpenAI + LoRA** — confirms the fix staged in [submission-fixes/](../../submission/fixes/) |
| `max_output_tokens` | organizer used 16384 | **default is 16,384**, and their gotcha #1 pairs it with `thinking_budget: 4096` |
| Sandbox backend | "docker preferred, subprocess fragile" | **subprocess is the supported path for no-Docker environments like Kaggle notebooks** |

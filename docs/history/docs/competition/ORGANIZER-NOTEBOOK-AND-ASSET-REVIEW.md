# Organizer notebook + your asset review
### Sources unlocked by the `KGAT_` token · 12 Oct 2026

## 0. What the token unlocked

The Kaggle web API (`api/i/...`) authenticates by **cookie + XSRF**, not Bearer, so it stays anonymous. The **v1 REST API** accepts the token. Verified by control: `api/v1/kernels/list?user=joshdilipkumarpatel` returns **401** with no token or a bogus token, **200** with yours. That opened:

- **`kernels/pull/<owner>/<slug>`** — full notebook sources, the thing I could never fetch before.
- **`datasets/view`** and **`datasets/download`** — your private datasets.

---

## 1. Your datasets — verdict: **useful, and one of them already solves the blocker**

| Dataset | Size | Verdict |
|---|---|---|
| `joshdilipkumarpatel/wheels` | 56.5 MB | **Directly solves the Python 3.13 problem** (see §2) |
| `joshdilipkumarpatel/tourch-off-cutless` | 1.02 GB | Addresses the organizer's own cutlass hack (see §3) |
| `joshdilipkumarpatel/train-wheels` | 1.2 MB | Pure-Python training stack: `accelerate-1.15.0`, `peft-0.21.2` |
| `joshdilipkumarpatel/gemma4dev-submission` | 7 KB | **Your ADK submission bundle** — reviewed in §4 |
| `joshdilipkumarpatel/gamma4-reranker-data` | 163 KB | **129 reranker records, one per public dev task** (`instance_id`, `repo`, `issue`) |

### `wheels` — 9 wheels, all `cp313`

~~~
apache_tvm_ffi-0.1.13.post3-cp313-cp313-manylinux_2_24_x86_64...
cbor2-6.1.4-cp313-cp313-manylinux_2_28_x86_64.whl
ijson-3.5.1-cp313-cp313-manylinux2014_x86_64...
msgspec-0.21.1-cp313-cp313-manylinux2014_x86_64...
nvidia_cudnn_frontend-1.18.0-cp313-cp313-manylinux_2_27_x86_64...
outlines_core-0.2.11-cp313-cp313-manylinux_2_17_x86_64...
pybase64-1.5.0-cp313-cp313-manylinux1_x86_64...
setproctitle-1.3.7-cp313-cp313-manylinux1_x86_64...
xgrammar-0.2.5.post1-cp313-cp313-manylinux_2_27_x86_64...
~~~

Audited with [tools/wheel_compat_audit.py](../../tools/wheel_compat_audit.py) against `cp313` on `linux_x86_64`:

~~~
scanned: 9 | compatible: 9 | INCOMPATIBLE: 0
~~~

These are precisely the **vLLM-adjacent compiled dependencies** (structured-output engines `outlines_core`/`xgrammar`, serializers `msgspec`/`ijson`/`cbor2`, `setproctitle`, `pybase64`, `nvidia_cudnn_frontend`) that a cp312-ABI wheelhouse would fail to supply. **You have already built the cp313 rebuild set** — this is the "S2" fix in [PYTHON313-WHEELHOUSE-PLAN.md](../plan/PYTHON313-WHEELHOUSE-PLAN.md), done.

### `gamma4-reranker-data`
129 records (`instance_id`, `repo`, `issue`) — exactly one per public development task. This is the raw material for the localisation/reranking phase of the plan, and it doubles as the evaluation set for the paper's ablation A2/A3.

---

## 2. The definitive Python 3.13 answer

I can now read the **organizer's own install cell** (Getting Started, cell 2). It does **not** filter by ABI tag — which reframes the problem:

~~~python
WHEELHOUSE_DIR = Path('/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse')

# 1. remove broken cutlass .pth hooks
for pth_pattern in ('/usr/local/lib/python*/dist-packages/*cutlass*.pth',
                    '/usr/local/lib/python*/site-packages/*cutlass*.pth'):
    for pth in glob.glob(pth_pattern):
        try: os.unlink(pth)
        except OSError: pass

# 2. restore the PEP 440 '+cu128' local version tag that Kaggle strips on upload
tmp_whl = Path('/tmp/wheelhouse'); tmp_whl.mkdir(parents=True, exist_ok=True)
for w in WHEELHOUSE_DIR.glob('*.whl'):
    if 'cutlass' in w.name.lower(): continue
    target_name = w.name.replace('cu128', '+cu128') if ('cu128' in w.name and '+' not in w.name) else w.name
    target = tmp_whl / target_name
    if not target.exists(): os.symlink(w, target)

# 3. install everything, no filtering, no dependency resolution
wheels = sorted(str(w) for w in tmp_whl.glob('*.whl'))
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--force-reinstall', *wheels], check=True)
~~~

**Three conclusions that change the diagnosis:**

1. **The official wheelhouse does not need ABI filtering** — it is built to match the notebook interpreter. If `pip` rejects a wheel there, the cause is not the wheelhouse but a **foreign wheel set** mixed in (a copy, a mirror, or a self-built set). That is exactly the situation your `wheels` dataset fixes.
2. **The real gotcha is `+cu128`.** Kaggle **strips the `+` local-version tag from filenames on dataset upload**, which breaks vLLM's version pin matching. The organizer works around it with **symlinks that restore `+cu128`** — do this whenever you install a self-built wheel set, or pin by content rather than filename.
3. **Cutlass `.pth` hooks must be deleted first.** They are broken in this image and will poison the import path.

**Therefore your wheel strategy should be:** official wheelhouse (unfiltered, with the `+cu128` symlink trick and cutlass cleanup) **+ your 9 cp313 rebuilds layered on top** for anything the wheelhouse lacks. Use [tools/wheel_compat_audit.py](../../tools/wheel_compat_audit.py) on any *additional* wheel set before installing it.

---

## 3. `tourch-off-cutless` — your complementary fix

Your 1.02 GB "Tourch off - Cutless" dataset appears to be a torch build with cutlass removed, which addresses the same root cause as the organizer's step 1 from the other direction. Worth documenting which one you actually rely on at runtime, because shipping both is 1 GB + 56 MB of attachments per notebook session.

---

## 4. Review of your submission bundle (`gemma4dev-submission`)

**Architecture** — a `SequentialAgent` with a clean staged pipeline, which is the shape the plan recommends:

~~~
agent.yaml                 name: swe_baseline_agent, agent_class: SequentialAgent
  sub_agents/locate.yaml      → locate
  sub_agents/edit.yaml        → edit
  sub_agents/verify.yaml      → verify
  sub_agents/code_analyzer.yaml   (registered, not in the sequential chain)
prompts/{system,locate,edit,verify,analyzer}.md
~~~

`eval_config.yaml` → `timeout_seconds: 120`, `max_tool_calls: 30`, `max_time_minutes: 5.0`, `max_turns: 60`.
`configs/sampling.yaml` → temp 0.2, top_p 0.95, top_k 64, **max_output_tokens 8192**, `thinking_level: medium`, `thinking_budget: 2048`, `include_thoughts: true`.

### Defects found

| # | Issue | Evidence | Fix |
|---|---|---|---|
| **1** | **`thinking_level` must be removed.** LiteLLM maps it to OpenAI `reasoning_effort` and it breaks the Gemma path. | Organizer cell 4 comment: *"Ensure sampling.yaml omits thinking_level (mapped to OpenAI reasoning_effort by LiteLLM)"* — the organizer deliberately strips it | Delete the key; keep `thinking_budget` + `include_thoughts` |
| **2** | **Budget mismatch between prompt and config.** The system prompt promises "at most 20 tool calls and 8 minutes"; `eval_config` allows 30 calls / **5 minutes**. The harness enforces the config, so the prompt over-promises time it will never get. | prompt vs `eval_config.yaml` | Align: state the *configured* values, ideally injected from config |
| **3** | **Output budget halved vs the official reference.** 8192 vs the organizer's 16384. | organizer cell 4 vs your sampling.yaml | Deliberate? If not, test both — this is exactly the `T_out` variable the notebook spec flags |
| **4** | `top_k: 64` is absent from the organizer's reference config | organizer cell 4 | Fine if intentional; note it as a tuned parameter to ablate |

### What is genuinely good here
- The locate → edit → verify decomposition matches the Agentless-style chassis the literature favours.
- The system prompt already encodes several hard-won lessons: **"search_similar_code with a symbol name only, do not pass a sentence"** (matches the tool's real semantics), read_file windowing at 150 lines, "run one targeted test, not the suite", "**edit library code only, never tests/**", "do not create new files", and "submit_patch does not spend a tool call".
- Those last three directly protect PASS_TO_PASS and avoid the scratch-file leakage that `git add -N .` would otherwise capture.

---

## 5. Next actions

1. **Fix defect #1** (remove `thinking_level`) — it is a one-line change with a documented upstream reason.
2. **Reconcile the budget** in the prompt with `eval_config.yaml`.
3. **Diff your `wheels` set against the wheelhouse** to confirm the 9 rebuilds cover every package vLLM actually needs. I can do this properly if you want me to pull the 880 MB wheelhouse and enumerate its 42 files (I have not done so yet — it is a large download into a OneDrive-synced workspace, so I would stage it in the OS temp directory).
4. **Preserve the reranker data's provenance** — 129 records is exactly the public dev set, so it must not be used as a training target for the hidden split.


---

# Addendum — official `sample_submission` obtained, and an exact diff against yours

The competition-data download endpoint **requires URL-encoded slashes** (`sample_submission%2Fagent.yaml`), which is why the plain path 404s. With that, the full official reference bundle is now in [kaggle_raw/sample_submission/](../../submission/reference/).

## Official reference files

**`agent.yaml`** — a **flat `LlmAgent`**, not a SequentialAgent:
~~~yaml
name: swe_baseline_agent
model: gemma-4-31b-it-qat-w4a16-ct
adapter: main_lora
instruction: !include prompts/system.md
tools: [run_command, read_file, edit_file, write_file, get_status, submit_patch,
        get_code_neighbors, search_similar_code, get_code_subgraph,
        {agent_tool: {config_path: sub_agents/code_analyzer.yaml, skip_summarization: true}}]
generate_content_config: !include configs/sampling.yaml
~~~

**`configs/sampling.yaml`** — **no `thinking_level`**:
~~~yaml
temperature: 0.2
top_p: 0.95
max_output_tokens: 16384
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
~~~

**`eval_config.yaml`** — the reference is deliberately tiny: `timeout_seconds: 60`, `max_tool_calls: 10`, `max_time_minutes: 1`, `max_turns: 50`.

**`sub_agents/code_analyzer.yaml`** — its own adapter (`tool_lora`), read-only tools, and `!include ../prompts/analyzer.md` (relative to the including file).

**`adapters/main_lora/adapter_config.json`** — **rank 4**, `lora_alpha: 8`, `target_modules: [q_proj, o_proj]`, `layers_to_transform: [0]`. The reference adapter is *tiny* and single-layer.

## Your bundle vs the reference

| Aspect | Yours | Official | Verdict |
|---|---|---|---|
| `thinking_level` | `medium` | **absent** | **Remove it** — README §2.4 says to omit it on vLLM/OpenAI, *especially with LoRA* |
| `max_output_tokens` | 8192 | **16384** | Raise. README gotcha #1 pairs **4096 thinking budget with 16384 output** specifically to avoid `<|tool_call>` truncation |
| `thinking_budget` | 2048 | **4096** | Raise — 2048/8192 is *more* exposed to the truncation failure the README warns about |
| `top_k` | 64 | absent | Fine — any `top_k >= 1` allowed |
| Architecture | `SequentialAgent` (locate→edit→verify) | flat `LlmAgent` + `agent_tool` | **Yours is legal and arguably better structured**; README §2.3 lists `SequentialAgent` as supported |
| Sub-agent hygiene | ✅ every sub-agent declares `model:`, uses `!include ../...`, sets `output_key`, and disables transfer | ✅ same pattern | **Correct** — no action needed |
| `eval_config` | 120 s / 30 calls / 5 min / 60 turns | 60 s / 10 calls / 1 min / 50 turns | Reference is a demo; yours is a defensible budget. Just align the prompt text (below). |

### One dead file

**`sub_agents/code_analyzer.yaml` is defined but never referenced.** Your `agent.yaml` chains only `locate → edit → verify`; nothing wires `code_analyzer_agent` in. In the official reference it is attached as an `agent_tool` with `skip_summarization: true` — which is exactly the README's gotcha #4 (delegate search so `read_file` output stays out of the root context). Either wire it in as an `agent_tool` or delete it.

### Remaining inconsistency

The system prompt says **"at most 20 tool calls and 8 minutes"**; `eval_config.yaml` grants **30 calls / 5 minutes**. The harness enforces the file. Also note README §7.1: **container setup is excluded** from `max_time_minutes`, so 5 minutes is 5 minutes of pure agent loop.



---

> **Resolution:** the dev wheelhouse v10 was downloaded via `?datasetVersionNumber=10` (range-request on the ZIP central directory, ~1 MB rather than 867 MB). Its **9 cp312 wheels match your 9 cp313 rebuilds 1:1 at identical versions**. See [PYTHON313-WHEELHOUSE-PLAN.md](../plan/PYTHON313-WHEELHOUSE-PLAN.md) §7.

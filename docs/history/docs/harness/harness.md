# The Evaluation Harness and the Declarative Agent-Config Stack

Researched 2026-10-12. Scope: Google ADK Agent Config, ADK Skills, the `swegemma` / `adk-submission` / `adk-eval-core` libraries, the sandbox lifecycle, the nine harness tools (esp. the AST-graph tools), and submission packaging/budget engineering.

Primary sources: official competition pages, ADK docs and source, the organiser's Getting-Started notebook (pulled through the unauthenticated Kaggle kernel API), the public harness wheelhouse, a third-party repo that runs the official harness locally, and competitor forum threads that quote `HARNESS_README.md`. Claims are labelled **[VERIFIED]**, **[INFERENCE]**, **[PARTIAL]** or **[UNVERIFIED]**.

---

## 0. Corrections and headline findings (read this first)

| # | Brief said | Evidence says | Confidence |
|---|---|---|---|
| 1 | "The eight provided tools" | There are **nine** predefined tools: `run_command, submit_patch, get_status, read_file, edit_file, write_file, get_code_neighbors, search_similar_code, get_code_subgraph`. | **[VERIFIED]** — [overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) and local [main_Model Selection, Budget, and Harness Rules.md](../../evidence/main_Model Selection, Budget, and Harness Rules.md) |
| 2 | Submission size limit 20 GB | The harness validator enforces **3 GiB** (sum of uncompressed entry sizes). Organiser Ryan Holbrook: "There's also a total submission limit of 3GB" (2026-09-28). | **[VERIFIED]** — Getting-Started notebook cell 12 asserts `MAX_SUBMISSION_SIZE_BYTES` with the message "Archive exceeds 3 GiB limit"; [topic 743964](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743964), local [forum_full_digest.md](../../evidence/forum/full_digest.md):694 |
| 3 | Skill "resources/" directory | ADK's `load_skill_resource` accepts paths beginning `references/`, `assets/` or `scripts/` only; anything else returns `INVALID_RESOURCE_PATH`. Put domain knowledge in `references/` (or `assets/`), not `resources/`. | **[VERIFIED]** (ADK source) + **[INFERENCE]** (that the competition does not patch it) — [skill_toolset.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/skill_toolset.py) |
| 4 | Base-model config is Gemini-only | Stock ADK Agent Config supports only Gemini, but the competition maps the required model name and adapter aliases onto LiteLLM ids of the form `openai/<name>` pointed at the in-notebook vLLM server. The Gemini restriction does not bind the scored path. | **[VERIFIED]** — [thread 743213](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743213), Getting-Started notebook cell 8 |
| 5 | (unstated) | The competition's agent class is **`SandboxedLlmAgentConfig`**, and callbacks resolve by name from a `CallbackRegistry` that is empty in `adk-submission 0.2.11`: callbacks are effectively **unavailable**. | **[PARTIAL]** — competitor reading, [thread 743964](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743964) |
| 6 | (unstated) | `!include` is **not** an ADK feature. ADK loads YAML with `yaml.safe_load` and has no include tag; the competition documents `!include` as part of *its* config language, so the compiler pre-processes it before handing YAML to ADK. | **[INFERENCE]** — competition rules vs. [config_agent_utils.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/config_agent_utils.py) |
| 7 | (unstated) | A compile gate cannot be enforced in-config: the submission compiler "never uses importlib" and the tool/model/callback registries are closed, so there is no pre-submit hook. Prompt wording is the only lever. | **[PARTIAL]** — quote of `HARNESS_README` in [thread 745774](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745774), local [forum_full_digest.md](../../evidence/forum/full_digest.md):526 |
| 8 | (unstated) | The wheelhouse is **versioned and mutating**. Graph-tool behaviour, editing behaviour and the thinking-budget path all changed between builds, sometimes without a version bump. Pin and fingerprint whatever you measure. | **[VERIFIED]** — [thread 748323](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323) |

Most useful external artefact found: the organiser's Getting-Started notebook source can be pulled **without authentication** from

```text
https://www.kaggle.com/api/v1/kernels/pull/ryanholbrook/getting-started-gemma-4-developer-agent
```

The response's `blob.source` is a JSON string containing the notebook. This is the authoritative reference path (model-server config, `Evaluator` wiring, compaction/caching config, `eval_config.yaml` keys, zip validation). A related unauthenticated call exists for any public notebook: `/api/v1/kernels/pull/<owner>/<slug>` (responses larger than ~100 KB are truncated by our fetcher, so large notebooks need another route).

---

## 1. Google ADK Agent Config YAML specification

Docs: [adk.dev/agents/config/](https://adk.dev/agents/config/) (source [adk-docs/docs/agents/config.md](https://raw.githubusercontent.com/google/adk-docs/main/docs/agents/config.md)). Generated syntax reference: [adk.dev/api-reference/agentconfig/](https://adk.dev/api-reference/agentconfig/) — the page renders the machine schema [AgentConfig.json](https://raw.githubusercontent.com/google/adk-python/refs/heads/main/src/google/adk/agents/config_schemas/AgentConfig.json) (194,754 bytes).

### 1.1 Status and project shape

* Agent Config is **experimental** (Python v1.11.0+, Java/Go v0.3.0+). **[VERIFIED, docs]**
* `adk create --type=config my_agent` emits `my_agent/root_agent.yaml` plus `.env`.
* Run with `adk web`, `adk run`, `adk api_server`; or programmatically `from google.adk.agents import config_agent_utils; agent = config_agent_utils.from_config("my_agent/root_agent.yaml")`. **[VERIFIED, docs]**
* The competition ships `agent.yaml` at the zip root instead of `root_agent.yaml`; the harness calls `compile_submission()` on it. **[VERIFIED, notebook + thread 743213]**

### 1.2 Root schema (LlmAgent)

Derived from [llm_agent_config.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/llm_agent_config.py), [base_agent_config.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/base_agent_config.py), [common_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/common_configs.py), [tool_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/tool_configs.py). **[VERIFIED]**

| Key | Type | Notes |
|---|---|---|
| `agent_class` | str | Default `LlmAgent`. Accepts the FQN of any `BaseNode` subclass. Newer ADK resolves config "via reflection", so `LlmAgentConfig`/`BaseAgentConfig` are deprecated shims. |
| `name` | str | **Required**. |
| `description` | str | Default "". Used as the tool description when the agent is exposed as a tool. |
| `model` | str | Model name string. Mutually exclusive with `model_code`. If unset, inherits from an ancestor or the process default. |
| `model_code` | `{name: FQN}` | Instantiate a `BaseLlm` (e.g. `LiteLlm`) from code. Blocked in practice in the competition (no arbitrary Python in the zip). |
| `instruction` | str | **Required**. Supports ADK placeholder syntax. |
| `static_instruction` | ContentUnion | Sent literally at position 0 with no placeholder processing; when set, `instruction` moves from system to *user* content. Enables context caching. |
| `include_contents` | `default` / `none` | `none` drops conversation history for that agent. |
| `output_key` | str | Store the agent's final text in session state under this key. |
| `input_schema` / `output_schema` | `{name: FQN}` | Pydantic classes referenced by FQN. Drives AgentTool's function declaration and the request/response contract of a sub-agent used as a tool. |
| `disallow_transfer_to_parent` / `disallow_transfer_to_peers` | bool | Restrict ADK's automatic transfer tool. |
| `tools` | list[ToolConfig] | See 1.3. |
| `sub_agents` | list[AgentRefConfig] | `{config_path: sub_agents/x.yaml}` **or** `{code: pkg.module.agent}`; exactly one. `config_path` must be relative and must not escape the agent directory (realpath + commonpath check; absolute paths rejected). |
| `before_agent_callbacks` / `after_agent_callbacks` | list[`{name: FQN}`] | On `BaseAgentConfig`. |
| `before_model_callbacks` / `after_model_callbacks` / `before_tool_callbacks` / `after_tool_callbacks` | list[`{name: FQN}`] | On `LlmAgent`. |
| `generate_content_config` | `google.genai.types.GenerateContentConfig` | Sampling/thinking parameters (see 1.4). |
| `adapter` | str | **Competition-only.** Names a directory under `adapters/`. Not in the ADK schema. |

Extra-key handling: `LlmAgentConfig` is `extra='forbid'`; the deprecated `BaseAgentConfig` is `extra='allow'`; the reflection loader accepts suffix spellings via `_names_a_field` (`model_code` → `model`, `before_agent_callbacks` → `before_agent_callback`). **[VERIFIED, source]**

### 1.3 Tools

`ToolConfig = {name: str, args?: {...}}` — [tool_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/tool_configs.py). **[VERIFIED]**

* Built-ins by bare name: `google_search`, `google_maps_grounding`, `url_context`, `load_artifacts`, `exit_loop`, `preload_memory`, `get_user_choice`, `enterprise_web_search`, `load_web_page`, `AgentTool`, `LongRunningFunctionTool`, `McpToolset`, `ExampleTool`.
* Custom tools/toolsets by FQN: `my_package.my_tools.my_tool`.
* Factory form: `- name: my_library.my_tools.create_tool` plus `args:`.
* **`args` is blocked by default.** `_BLOCKED_YAML_KEYS = frozenset({"args"})` in [config_agent_utils.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/config_agent_utils.py); the error text is "the 'args' field is not allowed in agent configurations because it can execute arbitrary code." The only exception is `McpToolset`, whose args are validated as data. **[VERIFIED]**
* **`AgentTool`** wraps an agent as a callable tool: `tools: - name: AgentTool` plus `args: {agent: ./another_agent.yaml, skip_summarization: true}`. Its function declaration is built from the wrapped agent's `input_schema`/`output_schema`, otherwise from `{request: string}`. The ADK docstring now *discourages* direct `AgentTool` use in favour of `mode: single_turn` sub-agents. **[VERIFIED, source]**
* The competition says "custom subagents defined via `agent_tool`" (lower case). Whether the compiler expects the ADK spelling `AgentTool`, a lower-case `agent_tool` tool name, or a sandboxed variant is **not resolved by any source I found**. **[UNVERIFIED]** — test against `compile_submission()`.

### 1.4 Generation / sampling parameters

`generate_content_config` is a `google.genai.types.GenerateContentConfig`: `temperature`, `top_p`, `top_k`, `max_output_tokens`, `candidate_count`, `stop_sequences`, `seed`, `presence_penalty`, `frequency_penalty`, and `thinking_config: {thinking_budget, include_thoughts}`. **[VERIFIED, genai types + notebook]**

In the competition the reference path keeps sampling **out** of `agent.yaml` in `configs/sampling.yaml` pulled in with `!include`. The Getting-Started notebook rewrites it to exactly:

```yaml
temperature: 0.2
top_p: 0.95
max_output_tokens: 16384
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
```

with the comment that `thinking_level` must be omitted because LiteLLM maps it to OpenAI `reasoning_effort`. **[VERIFIED, notebook cell 4]**

Observed on the wire (third-party local run through llama.cpp): `temp=0.200` and `top_p=0.950` reached the server; `top_k=64` and `min_p=0.05` were *server* defaults; the 4096 thinking budget was not visibly enforced. **[PARTIAL]** — [EVALUATION.md](https://github.com/JGM-droid/Gemma-coding-agent/blob/main/docs/EVALUATION.md)

Known regression: from the wheelhouse build of 2026-10-08, `include_thoughts: false` no longer disables thinking when a budget is set; it only hides thoughts. On `transformers serve` (the default backend for `backend="transformers"`) the emitted body contains `chat_template_kwargs` and `thinking_token_budget`, which the server rejects with HTTP 422, surfacing as a misleading "Sandbox execution error" with `total_llm_calls: 0`. Workaround: set `thinking_budget: 0` (which removes both fields). **[VERIFIED by two independent reporters]** — [threads 747914](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747914) and [748323](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323)

### 1.5 !include, sandboxing, and what "additional restrictions" means

Official competition statements (local copy [main_Model Selection, Budget, and Harness Rules.md](../../evidence/main_Model Selection, Budget, and Harness Rules.md)):

* "`!include` Directives: Resolves file paths relative to the directory of the file containing the tag."
* "Sandboxing: Path traversal outside the submission root (e.g., via `../` or symlinks) is not allowed."
* "Allowed Tools: Your agent can only request tools provided by the competition harness or custom subagents defined via `agent_tool`."
* "The config language follows the Google ADK Agent Config specification with additional restrictions to prevent code execution outside of a sandbox."
* Host (2026-09-27): "Almost any kind of ADK 1.x configuration is allowed, as described in the Agent Config spec. We block anything that allows arbitrary code execution." and "We do not support ADK 2.x features." — [thread 743800](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743800)

ADK already ships much of the hardening the competition leans on **[VERIFIED, config_agent_utils.py]**:

* `yaml.safe_load` only.
* `_validate_module_reference` rejects **every** `sys.stdlib_module_names` top-level module plus a `_BLOCKED_MODULES` set that includes `yaml` and `ruamel` (because `yaml.unsafe_load` is a direct RCE primitive).
* The `args` key denylist, with the McpToolset exception.
* `AgentRefConfig.config_path`: absolute paths rejected; `os.path.realpath` + `os.path.commonpath` traversal check.
* The behaviour is switchable via `_set_enforce_denylist` / `_set_enforce_yaml_key_denylist`; the defaults *enforce*.

**What "additional restrictions" most plausibly means** (combining the rules, the closed registries and the wheelhouse) **[INFERENCE]**:

1. `tools[].name` is resolved against a **closed allow-list** (the nine harness tools, `AgentTool`, and sub-agent YAML), not arbitrary FQNs — otherwise ADK's `importlib` FQN resolution is itself code execution.
2. `*_code` / `code:` references and `model_code` are rejected or unresolvable (no competitor Python ships in the zip).
3. Callbacks are unreachable (empty `CallbackRegistry`).
4. Skill scripts and `run_command` are the only execution surfaces, and they run inside the persistent Docker sandbox, not on the host.
5. Zip entries are extension-filtered (`ALLOWED_SUBMISSION_EXTENSIONS`) and size-capped (3 GiB).
6. The compiler "compiles the submission without executing arbitrary competitor Python code (importlib is never used)".

Practical rule: **assume only YAML + prompts + markdown skills + LoRA adapters + skill scripts exist.** No helper Python modules, no custom tools, no callbacks.

---

## 2. ADK Skills (SKILL.md, resources, script execution)

Docs: [adk.dev/skills/](https://adk.dev/skills/) (source [docs/skills/index.md](https://raw.githubusercontent.com/google/adk-docs/main/docs/skills/index.md)); upstream spec [agentskills.io/specification](https://agentskills.io/specification). Python v1.25.0+, experimental. **[VERIFIED]**

### 2.1 Directory and frontmatter

```text
my_agent/skills/<skill-name>/
├── SKILL.md            # required: YAML frontmatter + markdown body
├── references/         # extended instructions / domain knowledge (*.md)
├── assets/             # templates, schemas, data
└── scripts/            # executable scripts (.py/.js/.ts/...)
```

| Frontmatter field | Required | Constraint |
|---|---|---|
| `name` | yes | <=64 chars, lowercase a-z/0-9/hyphen, no leading/trailing/consecutive hyphens. **The directory name must equal `name`** or `load_skill_from_dir` fails. |
| `description` | yes | non-empty, <=1024 chars — the *only* text the model sees before loading. |
| `license` | no | name or bundled-file reference. |
| `compatibility` | no | <=500 chars (environment requirements). |
| `metadata` | no | map string -> string. |
| `allowed-tools` | no | space-separated pre-approved tools (experimental). |

Progressive disclosure: **L1** frontmatter (catalog), **L2** `SKILL.md` body (loaded on `load_skill`), **L3** resources (`references/`, `assets/`, `scripts/`) loaded on demand.

### 2.2 Toolset surface

`SkillToolset` ([skill_toolset.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/skill_toolset.py)) creates:

| Tool | When | Parameters | Semantics |
|---|---|---|---|
| `list_skills` | `discovery_mode=LAZY` (default) | — | Lists the catalog. `EAGER` drops this tool and injects `<available_skills>` XML into the system instruction instead. |
| `load_skill` | always | `skill_name` | Returns the L2 instructions. |
| `load_skill_resource` | always | `skill_name`, `file_path` | Returns resource text. **`file_path` must start with `references/`, `assets/` or `scripts/`**, otherwise `INVALID_RESOURCE_PATH`. Binary files return a status message, not bytes. |
| `run_skill_script` | when an environment or code executor exists | `skill_name`, `file_path`, plus **either** `command` (environment mode) **or** `args`/`short_options`/`positional_args` | Executes a bundled script. Default `script_timeout=300` s. |
| `search_skills` | only with a registry | query | Registry lookups. |
| `unload_skill` | lifecycle feature enabled | `skill_name` | Releases the skill and its tools. |

`SkillToolset.__init__` keywords: `skills`, `registry`, `code_executor`, `environment`, `skills_folder` (absolute; defaults to `<env working dir>/skills`), `script_timeout`, `save_output_artifacts`, `additional_tools`, `tool_name_prefix`, `tool_filter`, `discovery_mode`, `lifecycle_config`. Passing both `code_executor` and `environment` raises. **[VERIFIED, source]**

### 2.3 Injected system instruction (behaviours that matter)

The toolset injects rules the model is told to obey: load a skill **before** using it; follow it exactly and complete all steps in order; `load_skill_resource` is *only* for skill-bundled files, never runtime user files; **"If `load_skill_resource` returns any error, do not retry any path. Report the error to the user and stop."**; the same for script errors (`SCRIPT_NOT_FOUND`); "Loading a skill only retrieves its instructions; it does NOT complete your turn" — continue in the same turn; `unload_skill` is optional. When an environment exists, resources are materialised into `skills_folder` and `run_skill_script` accepts a `command`. **[VERIFIED, source]**

Error-path detail worth designing around: a missing resource increments an **invocation-scoped** counter; the *second* failure in the same invocation returns `RESOURCE_NOT_FOUND_FATAL` telling the model to stop. Do not encode "try a few likely paths" in a skill.

### 2.4 Competition mapping and known failure

Rules: "Each skill must be a directory containing a `SKILL.md` manifest with YAML frontmatter (`name: <skill-name>`). Scripts executed via `run_skill_script` run securely inside the competition's persistent Docker container, sharing filesystem access with `run_command` and debiting execution time against your central budget. Agents can inspect domain knowledge files using `load_skill_resource`." **[VERIFIED]** — [rules snapshot](../../evidence/main_Model Selection, Budget, and Harness Rules.md)

Observed failure mode **[VERIFIED by a competitor with reproduction]**: Gemma sometimes calls `run_skill_script` with `file_path` as a JSON **list**. ADK then calls `file_path.startswith(...)` on a list -> `AttributeError` -> it escapes to `swegemma/harness/agent_runner.py` ~L799-801 -> the task ends as "Sandbox execution error" with an **empty patch**, even if `submit_patch` already succeeded (the fallback extraction at L758-776 only runs on normal end, timeout, or call-limit). 33 of 960 task-runs (~3%), always on the first skill call or the first call after compaction; never when a correct earlier call was in context. Mitigations: keep skill invocations short and repeated, avoid making the first action a skill script call, and treat `run_skill_script` as optional for correctness. — [thread 745028](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745028)

---

## 3. swegemma, adk-submission, adk-eval-core

### 3.1 Public availability

* **PyPI: none of the three exist.** `https://pypi.org/pypi/{swegemma,adk-submission,adk-eval-core}/json` returns HTTP 404 (checked 2026-10-12). **[VERIFIED]**
* **GitHub: no official repos.** Repository search returns no organiser-owned project. One third-party repo uses the harness: [JGM-droid/Gemma-coding-agent](https://github.com/JGM-droid/Gemma-coding-agent). **[VERIFIED]**
* **They do ship as wheels** in the public Kaggle dataset [Gemma 4 Developer Agent Wheelhouse](https://www.kaggle.com/datasets/metric/gemma-4-developer-agent-wheelhouse/data) (`metric/gemma-4-developer-agent-wheelhouse`, ~880 MB, 42 files listed). Visible members include `adk_eval_core-0.1.0-py3-none-any.whl`, `adk_submission-0.2.13-py3-none-any.whl`, `google_adk-1.36.1-py3-none-any.whl`, `google_genai-2.11.0-py3-none-any.whl`, the vLLM stack (`outlines_core`, `llguidance`, `flashinfer_*`, `bitsandbytes 0.46.1`, `compressed_tensors`, ...) and an `anthropic` wheel. The competition dataset itself is 524 files / 22.42 GB per a competitor's audit. **[VERIFIED]**
* Version pins seen in practice: `swegemma 0.2.7 -> 0.2.10 (Oct 8) -> 0.2.11 (Oct 9) -> 0.2.12/0.2.13`, `adk-submission 0.2.11 -> 0.2.13`, `adk-eval-core 0.1.0`, `google-adk 1.36.1`, `google-genai 2.11.0`, `vllm 0.19.1` (patched). **[VERIFIED, multiple sources]**

### 3.2 swegemma — the control plane

Observed public API surface **[VERIFIED from the Getting-Started notebook and third-party usage]**:

```python
from swegemma.models import load_tasks
from swegemma import graph as sg     # get_graph, get_neighbor,
                                     # get_similar_nodes, get_induced_subgraph
from swegemma.config import (EvalConfig, build_submission_limits,
                             ALLOWED_ADAPTER_EXTENSIONS,
                             ALLOWED_SUBMISSION_EXTENSIONS,
                             MAX_SUBMISSION_SIZE_BYTES)
from swegemma.evaluate import Evaluator
# internals referenced in forum reports:
#   swegemma.tools.create_tools()
#   swegemma.tools.graph.<tool>(ctx, **args)
#   swegemma.models.registry.resolve_swegemma_adapter / setup_gemma_model_registry
#   swegemma.models.discovery.validate_single_declared_model   # removed in 0.2.11
#   swegemma.harness.agent_runner, swegemma.harness.container_setup
```

`Evaluator.evaluate_task(task, task_index, total_tasks)` returns a result carrying `.resolved`, `.test_exit_code`, `.agent_patch`, `.tool_calls`, `.duration_seconds`. `EvalConfig` fields observed: `tasks_path, snapshots_dir, results_dir, submission_dir, models, sandbox, timeout_seconds, max_time_minutes, max_tool_calls, max_turns, limits, generation_constraints, adapter_manifest, context_cache_config, events_compaction_config, graph_dir, embeddings_dir, wheels_dir, verbose`. **[VERIFIED, notebook cell 10]**

Local CLI (third-party runbook, swegemma 0.2.7) **[VERIFIED]** — [EVALUATION.md](https://github.com/JGM-droid/Gemma-coding-agent/blob/main/docs/EVALUATION.md):

```bash
swegemma eval --tasks kaggle_data/tasks.jsonl --snapshots-dir kaggle_data/snapshots \
  --submission-dir kaggle_data/sample_submission --results-dir results/run1 \
  --image swebench-sandbox:latest --sandbox docker \
  --models-yaml /path/to/dev_models.yaml \
  --task-ids rich_3894 rich_3278 ... \
  --max-tool-calls 30 --max-time-minutes 20 --timeout-seconds 300 \
  --concurrency 1 --display single --verbose
# also: --task-id X, --skip-agent-patch, --sandbox subprocess
```

Operational findings from that runbook **[VERIFIED]**:

* **The CLI does not read the submission's `eval_config.yaml`.** Only the Kaggle inference script does. CLI flags set the budgets.
* `--max-turns` omitted means *no* turn budget; the runner falls back internally to **500 LLM calls**. Passing it explicitly also injects a "max loop iterations" line into the task prompt, so it changes behaviour.
* Installing the five wheels normally pulls ~175 packages (torch 2.14, triton, CUDA `nvidia-*`) because `swegemma` declares `torchvision`/`accelerate`; a **37-package** headless install suffices for the control plane (plus `google-cloud-storage`, imported by ADK at module level, and `authlib`/`joserfc` for the agent path).
* Task order is `tasks.jsonl` order, not CLI order.
* `--sandbox subprocess` creates a per-task venv with the *host* Python (`venv.create(with_pip=True)`); it fails where `ensurepip` is absent because the fallback catches only `Exception`, not `SystemExit`.
* Artifacts per run: `summary.json`, `task_results.jsonl`, `patches/<id>.patch`, `test_outputs/<id>.log`, `traces/trace_<id>.json`, `logs/<id>.log`.

Internal behaviours and quirks **[VERIFIED/PARTIAL]**:

* `agent_runner.py` wraps the agent session in `asyncio.timeout(max_time_minutes*60)`; `max_tool_calls` and `max_turns` are counted. Hitting the 12 h global limit historically **errors** the whole submission; a fix to score unfinished tasks as 0 was planned.
* `container_setup._ensure_container_site_packages -> _inspect_wheels_dir -> _deduplicate_wheels` keeps the **highest py3.13-compatible version of each package** in `wheels/` and unpacks them into `/usr/local/lib/python3.13/site-packages` once, in one set shared by every task.
* `_build_unpacked_wheels_tar` caches that set at `/tmp/swegemma_sp_cache_v8/sp_base.tar`, **keyed only by the cache filename**. Adding or replacing wheels has no effect until the directory is deleted. **[VERIFIED, two independent reports]**
* `sandbox/setup.py --fast-path` installs nothing; it only adds `/workspace` through a `.pth` file. Consequences: bundled repo releases in site-packages can shadow the patched workspace (`requests`, `httpx` src-layout), and version constraints are never resolved.
* Graph tools are "only enabled when the graph and embedding files exceed 100 bytes" (per `HARNESS_README`, quoted in [thread 742911](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742911)).

### 3.3 adk-submission — submission compiler + model server

**[VERIFIED]** surface:

```python
from adk_submission import VllmConfig, VllmServer, discover_adapters
from adk_submission.discovery import discover_declared_models
from adk_submission.server import spawn_transformers_server
# adk_submission.resolvers.generation      (sampling/thinking resolution)
server = VllmServer(vllm_cfg, adapter_manifest=adapters); server.start()
models = server.create_model_registry(aliases=[declared_model, TARGET_MODEL_NAME],
                                      model_prefix='openai/', api_key='EMPTY')
# compile_submission(path) -> full LlmAgent tree        (thread 743213)
# discover_adapters(dir, adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
```

* `VllmConfig` reference values (notebook cell 8): `tool_call_parser='gemma4'`, `reasoning_parser='gemma4'`, `max_model_len=32768`, `dtype='bfloat16'`, `gpu_memory_utilization=0.90`, `enable_auto_tool_choice=True`, `enable_lora=True`, `max_loras=8`, `max_lora_rank=128`, `tensor_parallel_size = 4/2/1` by GPU count, `startup_timeout=1200`.
* Adapter routing: `adapter: <name>` is rewritten into a LiteLLM model id **`openai/<name>`** (`swegemma/models/registry.py: resolve_swegemma_adapter`, `_make_adapter_model` inside `setup_gemma_model_registry`). `swegemma` never starts the server; the endpoint comes from the env vars `MODEL_PROXY_URL` / `LITELLM_API_BASE` / `LOCAL_INFERENCE_URL` / `OPENAI_BASE_URL`, and the **server side** must have registered the adapter as a vLLM LoRA module (`--lora-modules <name>=<path>`). **[VERIFIED, thread 743213]**
* Compilation "never uses importlib" and the tool/model/callback registries are **closed** (quoted `HARNESS_README`).
* `adk_submission.server.spawn_transformers_server` is the default for `backend="transformers"` and is currently broken on the shipped wheelhouse by the 422 issue in section 1.4 — including for the **official `sample_submission`**.

### 3.4 adk-eval-core (0.1.0)

Least documented. It appears only as a wheel and an import in the wheelhouse/runbooks. Given that `swegemma` owns the control plane and `adk-submission` owns compilation/serving, the most plausible role is the **Phase-2 patch-application + test-verification core** (the "released verification source" the blog refers to). **[UNVERIFIED]** — no public docs, API listing, or source found. Do not design around an assumed API.

### 3.5 Independent local evaluation (substitute)

[Thread 745143](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745143) points to [github.com/damsolanke/gemma4-swe-kit](https://github.com/damsolanke/gemma4-swe-kit): `g4kit-curate`, `g4kit-render-distill --mask-error-turns`, `g4kit-train-mlx`, `g4kit-mlx-to-peft`, `g4kit-check-peft`, `g4kit-canary` (verifies an adapter actually changes vLLM logits), `tools/fuzz_vllm_parser.py` (reproduces 74 hangs in the Gemma parser). Companion dataset: `adesolanke/gemma4-swe-agent-trajectories`. **[VERIFIED, self-reported]**

---

## 4. Sandbox lifecycle

The data description calls it the **"two-container sandbox lifecycle"**. The rules describe one persistent Docker container; the notebook shows a separate model server. The topology that best fits all evidence:

```text
[phase 1: patch generation]
  agent config + adapters --> swegemma Evaluator --> ADK agent loop
                                     |                    |
                                     |                    +-- tool calls --> Sandbox container #1
                                     |                    |                  (persistent, /workspace,
                                     |                    |                   /wheels read-only, bash, pytest)
                                     +-- model requests -> vLLM / transformers server (separate process,
                                                           Gemma 4 31B + registered LoRA modules)
[phase 2: verification]
  agent patch --> fresh Sandbox container #2 (or fresh per-task sandbox)
              --> restore protected test files --> apply test_patch
              --> pytest on targets derived from test_patch --> resolved / not
```

**[INFERENCE]** for the exact container topology; **[VERIFIED]** for a separate model server, a persistent agent sandbox, fresh verification, and git-based patch extraction.

### 4.1 Sandbox container

* Image `swebench-sandbox:latest` built from `docker/Dockerfile.sandbox` (base `python:3.13-slim` in the public variant `Dockerfile.public`): Python 3.13, `git`, `pytest`, build backends (`setuptools`, `hatchling`, `flit-core`, `poetry-core`, `pdm-backend`), plus `imp.py` and `telnetlib.py` shims for 3.13-removed stdlib modules. `WORKDIR /workspace`. **[VERIFIED]**
* Third-party build evidence: 387 MB image; Python 3.13.15, pytest 9.1.1, pytest-timeout 2.1.0, git 2.47.3, `/bin/bash`; limits enforced as `--memory=4g --cpus=2` (cgroup `memory.max` 4294967296, `cpu.max` `200000 100000`). **[VERIFIED]**
* `/wheels/` is mounted **read-only**; `sandbox/setup.py` inspects `pyproject.toml`/`setup.cfg`/`requirements.txt`, resolves wheels offline, runs `pip install --no-index --find-links=/wheels -e .`, and **creates a clean baseline git commit** so `git diff HEAD` captures only agent edits. The container's site-packages is pre-populated first (section 3.2), which is why the editable install can silently be a no-op (`--fast-path`).
* Environment pathologies to plan around: missing `typing_inspection` (pydantic >= 2.11 needs it, so most FastAPI tasks fail even with the gold patch), missing `inline-snapshot`/`dirty-equals`/`pytest-httpbin`, and the "newest version per package" rule selecting starlette 1.6.0 (which removed `Router(on_startup=...)`). Host response: "I can confirm that the hidden tasks validate at 100% with a 'gold patch' submission" — so this is a **public-data/local-eval distortion**, not a hidden-set problem. **[VERIFIED/PARTIAL]** — [threads 743973 and 747248](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747248)

### 4.2 Baseline commit and patch extraction

`submit_patch()` per the rules: `git add -N .` then capture `git diff HEAD` from `/workspace`. The blog's reading of the released tool says it first tries `git diff --binary _swegemma_baseline` and falls back to `git diff --binary HEAD`. **[PARTIAL — two descriptions differ]**

Consequences:

* `git add -N .` makes **untracked files appear in the diff**: a reproduction script or scratch file left in the repo becomes part of your submission. Clean up, or keep scratch outside the repo.
* From the 2026-10-08 build, edits to **test files are dropped from the submitted patch** and the repository listing in the first prompt is pruned. **[VERIFIED, thread 748323]**
* The verifier tries to restore protected test/runner files with one bulk `git checkout HEAD -- ...`; a single missing pathspec can abort the whole restore (failure suppressed), so a modified tracked test may survive into verification. **[PARTIAL, blog + thread 744825]**

### 4.3 Context, compaction, caching

* Serving window: **32,768** tokens (`max_model_len=32768`, `-c 32768`). Admission constraint: `prompt + requested_output <= 32768` — with `max_output_tokens: 16384` keep prompts under ~16k; with 8192 under ~24.5k. **[VERIFIED]**
* Reference-path settings in the notebook: `ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10)` and `EventsCompactionConfig(compaction_interval=15, overlap_size=2, token_threshold=14336, event_retention_size=5)`. **[VERIFIED, notebook cell 10]**
* `HARNESS_README` reportedly states `compaction_interval = 5` with `token_threshold = 14,336` — a **contradiction** with the notebook's 15 that nobody has resolved; the scored values are unpublished. **[PARTIAL]** — [thread 744692](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744692)
* ADK's `EventsCompactionConfig` validator requires the pairs `(compaction_interval, overlap_size)` and `(token_threshold, event_retention_size)` to be set together, and at least one trigger pair. **[VERIFIED, apps/_configs.py]**
* Compaction cannot trigger *at* the context limit, and overflow discards the patch — so leave headroom and call `submit_patch()` before long reads. **[PARTIAL, thread 744692]**
* Output budgets: `run_command` output truncated at **5,000 characters**; `read_file` capped at **150 lines / 10,000 characters**; `search_similar_code` was unbounded until the host capped it to `max_stdout_chars` (2026-09-30 fix). **[VERIFIED, blog + thread 744577]**

---

## 5. The nine tools — exact semantics and how to exploit them

Verbatim signatures from the competition rules (local [main_Model Selection, Budget, and Harness Rules.md](../../evidence/main_Model Selection, Budget, and Harness Rules.md)).

| Tool | Signature | Semantics / gotchas |
|---|---|---|
| `run_command` | `(command: str) -> str` | `/bin/bash -c` inside `/workspace`. Output truncated ~5,000 chars. Per-command timeout from `timeout_seconds` (default 300 s; the sample submission uses 60 s). Counts against the tool-call budget; elapsed time counts against the global 12 h. |
| `submit_patch` | `() -> str` | `git add -N .` + `git diff HEAD` in `/workspace`; returns the diff. Does **not** end the task, so call it early and again at the end. Scratch files leak into it. |
| `get_status` | `() -> str` | Live budget consumption + patch status. The only in-loop budget oracle; pair with a prompt rule to call it every N tool calls. |
| `read_file` | `(filepath, start_line=None, end_line=None)` | `/workspace`-relative, 1-indexed **inclusive** slicing; harness caps 150 lines / 10,000 chars, so window explicitly rather than reading whole files. |
| `edit_file` | `(filepath, old_string, new_string, allow_multiple=False)` | Existing **non-empty** file in `/workspace`. Observed failures: argument loss ("mandatory input parameters are not present", returned by ADK **without running the tool**) — 105/524 calls in one public run, 85 of them from 6 tasks, often byte-identical resends; code fragments appearing as argument names; docstring/triple-quote content. Since 2026-09-30 there is a fallback that retries with escapes removed. |
| `write_file` | `(filepath, content)` | Create/overwrite with `mkdir -p`. Best for brand-new files; prefer `edit_file` for existing code so the diff stays minimal. |
| `get_code_neighbors` | `(node, edge_type=None, max_neighbors=50)` | Incoming + outgoing neighbours of a symbol in the repo AST graph. |
| `search_similar_code` | `(query, k=10)` | Top-`k` graph nodes by cosine similarity to `query` against the pre-computed 256-d embeddings. |
| `get_code_subgraph` | `(nodes: list[str])` | Induced subgraph (all nodes + interconnecting edges) over the given symbols. |

### 5.1 Graph and embedding facts (the part that changes strategy)

* Node ids are fully-qualified Python symbol paths (e.g. `fastapi.routing._prepare_response_content`), and each node also carries `text` = the full source of that definition at `base_commit`. A graph tool can therefore hand you **source code**, not just names. **[VERIFIED, data description]**
* Graphs are NetworkX JSON with `directed=true`, `multigraph=true`. **The only edge type is `calls`** in all four public repos — no import edges, no containment edges, **no module-level nodes**. **[VERIFIED, two audits]**
* **`async def` functions are absent from the graphs** (0 of 305 audited; 0 of 232 in fastapi's package; 0 of 46 in httpx). In 16 of 121 training tasks whose reference fix lands in a function/class body, at least one changed function is async and unreachable through the graph tools. The host confirmed this is intended and will not be fixed, and stated that **none of the private-repo test tasks touch `async def`** (<=1.8% of those functions). So the graph tools are safe to rely on for the scored set — but not for local FastAPI/httpx CV. **[VERIFIED]** — [threads 745998](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745998) and [742911](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742911)
* **129 of 256 graph files and 129 of 256 embedding files are 0-byte after download** (zip cannot store hard links). Exactly one readable copy survives per commit, possibly under a *different task's* name. Copy the readable sibling over the empty ones before any local run. Combined with the ">100 bytes" enable check, this silently disables all three graph tools for many tasks. **[VERIFIED]**
* **`search_similar_code` does not embed your query.** The query is resolved against *existing symbol keys or suffixes* in the embedding archive, then nearest neighbours are returned: it takes a **symbol name**, not an issue description. A prompt that says "search by keyword" against this tool returns 0 results — the default task message's "Code Intelligence Tools" section reportedly told the model to search by keyword, and `search_similar_code` returned **140 of 142 calls empty** across 91 public tasks in one audit. **[VERIFIED, blog + threads 744040 / 745220]**
* The embeddings are **near-collapsed**: 256-d, mean random-pair cosine ~0.78 (fastapi) / 0.90 (rich), 7-11% of pairs >= 0.99, ~2,635 distinct vectors among 3,619 nodes. Ranking is weak evidence. **[VERIFIED, two independent checks]**
* Graph-tool outputs were unreliable in early builds: 82/314 calls non-empty before Sep 30, 11 after, 270 after the Oct 8 fix; each answer is now ~5.8k chars, large enough to eat context. **[VERIFIED, thread 748323]**
* Tool registration is **unconditional** (`create_tools()` registers all nine); the `has_g`/`has_e` size check only gates prompt prose, not registration. **[VERIFIED, threads 743213 and 742911]**
* Calling an **undeclared** tool ends the task and discards the patch (host confirmed; fix in progress). **[VERIFIED, thread 745028]**

### 5.2 What an effective code-graph navigation routine looks like

Synthesis of the above, aimed at a small model with a 32k window and a tight tool budget **[INFERENCE — design guidance, not a measured result]**:

1. **Literal first.** `run_command` with `grep -rn "exact_identifier" <package>/` using names from the issue or traceback. The graph tools are a *second* hop, not a replacement for text search.
2. **Read a windowed slice** with `read_file` (<=150 lines), never whole files.
3. **Establish call structure before editing a shared helper:** `get_code_neighbors(node=<FQN>, edge_type="calls")`. Cheap for a leaf function; prevents blind edits to widely-called code.
4. **Seed similarity search with an exact symbol**, never prose: `search_similar_code(query="<FQN or unambiguous suffix>", k=5)`. Treat hits as "inspect next", not as candidates — the space is near-collapsed and answers are ~5.8k chars, so ask for small `k` and expect to pay context.
5. **Cluster, then decide:** `get_code_subgraph(nodes=[focal, *neighbours[:4]])` to see whether the fix crosses an interface boundary. Cap the node list hard.
6. **Edit -> verify -> submit:** `edit_file`; a *focused* test via `run_command` (`python -m pytest <closest test> -x -q`); `submit_patch()`; `get_status()` to see budget burn. Do **not** rely on a prompt-only "compile gate" — competitors watched it be skipped once a run degrades.
7. **Loop guards:** a per-shape rule binds better than "never repeat a command" (e.g. "after every edit, re-read the changed region before editing again") plus a hard, low per-task tool budget. Observed looping: the same `python3 -c` 69 times; 18 `edit_file` calls on one file; 3 of 10 tasks hitting a 100-call ceiling at temperature 0.2. **[VERIFIED, thread 745774]**

---

## 6. Submission engineering

### 6.1 Zip layout

```text
submission.zip
├── agent.yaml                 # REQUIRED, at archive root
├── eval_config.yaml           # per-task limits (read by the scorer, not by the CLI)
├── configs/sampling.yaml      # via !include
├── prompts/system.md          # via !include
├── sub_agents/*.yaml          # sub-agents / AgentTool configs
├── adapters/<name>/           # adapter_config.json + adapter_model.safetensors (PEFT)
└── skills/<skill-name>/       # SKILL.md (+ references/ assets/ scripts/)
```

**[VERIFIED]** — [main_Evaluation.md](../../evidence/competition-pages/main/Evaluation.md). The overview tree also shows a `resources/` directory, which conflicts with ADK's accepted prefixes (section 0, item 3).

### 6.2 Hard constraints

* **Size: 3 GiB total** (`MAX_SUBMISSION_SIZE_BYTES`; host: "total submission limit of 3GB"). The host notebook sums `info.file_size` (uncompressed) and asserts. **[VERIFIED]**
* **Extension allow-list:** every non-directory entry's suffix must be in `ALLOWED_SUBMISSION_EXTENSIONS` (imported from `swegemma.config`). The exact set is not published; the reference bundle contains only `.yaml`, `.md`, `.json`, `.safetensors`. A `.py` helper module is therefore suspect — keep Python inside `skills/*/scripts/`. **[PARTIAL/INFERENCE]**
* **Path traversal** outside the submission root (`../`, symlinks) is rejected.
* `agent.yaml` must be at the **root** of the archive, not inside a folder. `shutil.make_archive(base, 'zip', root_dir=AGENT_DIR)` produces exactly that.

### 6.3 Adapter naming and routing

* Layout: `adapters/<adapter_name>/{adapter_config.json, adapter_model.safetensors}`.
* Reference: `adapter: <adapter_name>` on any `LlmAgent`, including sub-agents and `AgentTool` agents — e.g. `main_lora` on the root coder and `tool_lora` on a read-only analyzer. The shipped `sample_submission` uses exactly those two names.
* Routing: the name becomes a LiteLLM id `openai/<name>`; the serving side must register it as a vLLM LoRA module. `VllmServer(adapter_manifest=adapters)` + `create_model_registry(aliases=[declared_model, TARGET_MODEL_NAME], model_prefix='openai/')` is the reference wiring.
* Server limits: `--enable-lora --max-loras 8 --max-lora-rank 128`. Adapters must be PEFT format with `.safetensors`.
* **Adapters are a scoring hazard.** With LoRA enabled the 4xL4 KV cache reportedly collapsed to ~7.6k tokens and longer prompts hung until the time budget expired (host patched it; wheelhouse v28 with a rank-16 adapter serves 28k-token prompts again, KV 36,432 -> 27,712 tokens). Multiple teams' adapter submissions ended in "Kaggle Error"/no score while a byte-identical non-adapter bundle scored 0.06-0.18. As of mid-October no public confirmation existed of a *scoring* run where an adapter demonstrably changed the result. **[VERIFIED, threads 744331 / 745364 / 748051]** Recommendation: keep a no-adapter bundle as the safe final submission until an adapter clears a scored run.

### 6.4 eval_config.yaml

Host (2026-10-17, [thread 743063](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743063)): the scorer reads **exactly four fields** — `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns` — and **the default is no limit**. Tasks are evaluated **sequentially**.

The host notebook parses it as:

```python
raw = yaml.safe_load((AGENT_DIR / 'eval_config.yaml').read_text())
section = raw.get('evaluation', raw)          # accepts either nesting
timeout_seconds  = int(section.get('timeout_seconds', 300))
max_tool_calls   = int(section.get('max_tool_calls', 100))
max_time_minutes = float(section.get('max_time_minutes', 60.0))
turns_raw        = section.get('max_turns', section.get('max_llm_calls'))
max_turns        = int(turns_raw) if turns_raw is not None else None
```

The `sample_submission`'s example values are reported as **10 calls / 1 min / 50 turns / 60 s command timeout**. **[VERIFIED, notebook + third-party audit]**

### 6.5 The 12-hour global budget

* 12 h wall clock covers **all** tasks, inclusive of sandbox setup, **excluding** patch validation. Public and private tasks are evaluated in the **same** 12 h run, sequentially. **[VERIFIED]**
* Historically, hitting 12 h **errored the whole submission**; the host planned to score unfinished tasks as 0 and, as of 2026-10-04, was reconsidering fairness ("we run both the public and the private tasks in the same 12 hour evaluation"). Treat overrun as total loss. **[VERIFIED, threads 743063 / 745805]**
* Do the arithmetic explicitly: with ~120 tasks, a per-task `max_time_minutes` of 6 gives <=12 h *before* validation and setup. Observed scored wall-clock of 22-46 h submit-to-scored includes queueing, which does not consume the agent budget but dominates your feedback loop. **[VERIFIED, thread 748443]**
* `get_status()` is the in-loop accounting tool. There is no cancel button in the UI, and only one submission may be pending at a time. Budget accordingly — roughly one experiment per day per team. **[VERIFIED]**

### 6.6 Output and packaging checklist

* The Kaggle inference script writes `/kaggle/working/submission.parquet` with columns `id` (instance_id) and `prediction` (unified diff, or the literal `NO_PATCH`). **[VERIFIED, data description]**
* Pre-submit validation worth mirroring locally (from the notebook): open the zip, sum uncompressed sizes against the 3 GiB constant, check every suffix against the allow-list, and call `compile_submission()` locally so a YAML error is found before spending the daily allowance.
* Because the wheelhouse mutates, **record the wheel-set hash with every measurement** (the third-party runbook fingerprints `filename size sha256` per wheel). A tool-behaviour rule derived from one build expires with the next one.

---

## 7. Uncertainty ledger

| Claim | Status |
|---|---|
| Exact `ALLOWED_SUBMISSION_EXTENSIONS` set | **[UNVERIFIED]** — the constant is imported but its value is not public. Assume `.yaml/.yml/.md/.json/.safetensors/.txt` only. |
| Whether the compiler accepts ADK's `AgentTool` spelling, a lower-case `agent_tool`, or both | **[UNVERIFIED]** |
| Whether `SandboxedLlmAgentConfig` is a distinct class or an alias, and its full field set | **[PARTIAL]** — named by a competitor reading 0.2.11; not in any public doc |
| `adk-eval-core` API/purpose | **[UNVERIFIED]** — wheel + import only |
| Scored values of `compaction_interval` / `token_threshold` | **[PARTIAL]** — HARNESS_README 5 / 14,336 vs. notebook 15 / 14,336; unresolved |
| "Two-container" exact topology (is the model server a *container*?) | **[INFERENCE]** from the notebook's in-process `VllmServer` and the blog's "separate resource limits" |
| Whether `submit_patch` scores the latest or the first captured patch | **[UNVERIFIED]** — assume latest; call it again at the very end |
| Kaggle platform per-file upload cap (the brief's "20 GB") | **[UNVERIFIED]** — the *harness* cap is 3 GiB; the platform cap may be larger, but the validator binds |

## 8. Actionable recommendations for the parent

1. **Fix the two premise errors** before planning: nine tools, and a **3 GiB** (not 20 GB) submission cap.
2. **Pull the Getting-Started notebook** through the unauthenticated kernel API (URL in section 0). It is the authoritative reference for `Evaluator`, `eval_config`, compaction and the vLLM config. Mirror its validation cell as a pre-submit gate.
3. **Do local evaluation with `swegemma eval --sandbox docker`** (the subprocess backend is fragile and uses host Python), with the wheel cache deleted first and with 0-byte graph/embedding siblings repaired. Do **not** expect the CLI to read `eval_config.yaml`.
4. **Design around the tool quirks:** seed `search_similar_code` with symbols only; clean the worktree before `submit_patch`; never send list-typed `file_path`; never declare a tool you do not want called; keep `thinking_budget: 0` in reserve for the `transformers` backend.
5. **Budget per task in `eval_config.yaml`** (all four fields), keep the sum comfortably under 12 h, and put `get_status()` in the loop.
6. **Prefer a no-adapter final submission** until an adapter clears a scored run; if shipping one, keep a separate adapter for an analyzer agent and expect KV-cache pressure.
7. **Build the prompt/skill layer, not code:** tools, models and callbacks are closed; YAML + prompts + markdown skills + scripts are the only extension points.

---

### Source list

Kaggle / competition
* [Overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) · [Data](https://www.kaggle.com/competitions/gemma-4-developer-agent/data) · [Rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules) · [Timeline](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/timeline)
* [Getting Started - Gemma 4 Developer Agent](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent) (source via `/api/v1/kernels/pull/`)
* [Gemma 4 Developer Agent Wheelhouse](https://www.kaggle.com/datasets/metric/gemma-4-developer-agent-wheelhouse/data)
* Threads: [742882](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742882) · [742911](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/742911) · [743063](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743063) · [743213](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743213) · [743800](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743800) · [743964](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/743964) · [744331](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744331) · [744577](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744577) · [744692](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/744692) · [745028](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745028) · [745143](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745143) · [745364](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745364) · [745774](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745774) · [745998](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/745998) · [747248](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747248) · [747914](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/747914) · [748323](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748323) · [748443](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion/748443)
* Local raw copies: [forum_full_digest.md](../../evidence/forum/full_digest.md) · [main_Model Selection, Budget, and Harness Rules.md](../../evidence/main_Model Selection, Budget, and Harness Rules.md) · [main_data-description.md](../../evidence/competition-pages/main/data-description.md) · [main_Evaluation.md](../../evidence/competition-pages/main/Evaluation.md)

Google ADK
* [Agent Config docs](https://adk.dev/agents/config/) · [raw markdown](https://raw.githubusercontent.com/google/adk-docs/main/docs/agents/config.md) · [Agent Config syntax reference](https://adk.dev/api-reference/agentconfig/)
* [Skills docs](https://adk.dev/skills/) · [raw markdown](https://raw.githubusercontent.com/google/adk-docs/main/docs/skills/index.md)
* Schema: [AgentConfig.json](https://raw.githubusercontent.com/google/adk-python/refs/heads/main/src/google/adk/agents/config_schemas/AgentConfig.json)
* Source: [config_agent_utils.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/config_agent_utils.py) · [llm_agent_config.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/llm_agent_config.py) · [base_agent_config.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/base_agent_config.py) · [common_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/agents/common_configs.py) · [tool_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/tool_configs.py) · [agent_tool.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/agent_tool.py) · [skill_toolset.py](https://github.com/google/adk-python/blob/main/src/google/adk/tools/skill_toolset.py) · [skills/models.py](https://github.com/google/adk-python/blob/main/src/google/adk/skills/models.py) · [apps/_configs.py](https://github.com/google/adk-python/blob/main/src/google/adk/apps/_configs.py)
* [Agent Skills specification](https://agentskills.io/specification)

Third-party
* [JGM-droid/Gemma-coding-agent](https://github.com/JGM-droid/Gemma-coding-agent) — [EVALUATION.md](https://github.com/JGM-droid/Gemma-coding-agent/blob/main/docs/EVALUATION.md) · [EXPERIMENTS.md](https://github.com/JGM-droid/Gemma-coding-agent/blob/main/docs/EXPERIMENTS.md)
* [pilkwangkim — From Issue to Verified Patch](https://pilkwangkim.github.io/posts/Gemma-4-Developer-Agent-From-Issue-to-Verified-Patch/)
* [damsolanke/gemma4-swe-kit](https://github.com/damsolanke/gemma4-swe-kit)

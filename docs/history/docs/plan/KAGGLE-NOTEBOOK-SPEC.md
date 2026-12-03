> **Prerequisite:** the CPython 3.13 vs cp312 wheel problem is diagnosed, with tooling and five ranked fixes, in [PYTHON313-WHEELHOUSE-PLAN.md](PYTHON313-WHEELHOUSE-PLAN.md). Resolve it before NB0 (a notebook that cannot import `swegemma` cannot run the repair step).

# Kaggle Notebook Execution Specification
### Project Gamma 4 — Google · The Gemma 4 Developer Agent Competition (Kaggle 149921)

**Companion to:** [Computational-Goal-and-Plan.md](Computational-Goal-and-Plan.md) (esp. §6 and the Revision 2 block), [harness.md](../harness/harness.md), [gemma4.md](../model/gemma4.md).
**Written:** 12 Oct 2026. **Status:** buildable execution spec. It *instantiates* §6 of the computational plan on Kaggle infrastructure, and it corrects two budget errors found while doing so (§1.2).

**Scope rule:** this file is the only place the Kaggle execution mechanics are defined. Every notebook, path, identifier and metric name in this project comes from here. If a notebook needs something not defined here, add it here first.

---

## 0. Reading order

| If you are… | Read |
|---|---|
| building a notebook | §1 (facts), §2 (conventions), then that notebook's entry in §4 |
| deciding what to run next | §6 (quota arithmetic) — it is the binding constraint, not compute |
| about to spend a scored submission | §8 (pre-flight checklist) |
| resuming after a session died | §5 (session and resume strategy) |

---

## 1. Fixed environment facts and the constraints they imply

### 1.1 Accelerator and quota ledger

| Resource | Spec | Project role |
|---|---|---|
| **Kaggle L4x4** | 4× NVIDIA L4, 24 GB each, 96 GB total, bf16-capable (sm89), **internet DISABLED**, **720 min** hard session cap, **bills quota at 2× the T4 rate** | everything GPU: vLLM serving, agent rollouts, local eval with the model in the loop, adapter canary, LoRA training fallback |
| **Kaggle T4x2 / P100** | sm75 / sm60, no bf16, cannot execute the W4A16 int4 kernels | **unusable for inference on the pinned checkpoint.** Usable only as a CPU-substitute host for docker-based *verification* (no model in the loop) |
| **Kaggle CPU notebook** | no GPU, 12 h cap, does not consume GPU quota | docker sandbox work: data repair, gold-patch control, patch verification, retrieval scoring, packaging, analysis, ledger flush |
| **Free TPU v5e-8** | bf16-only, JAX/MaxText/Tunix path | LoRA SFT (preferred) — see §4 NB7 |
| **Weekly GPU quota** | **~30 quota-hours/week**, reset weekly | the binding constraint of the entire project |

**Quota unit.** Define **1 quota-hour = 1 T4x2-equivalent GPU-hour**. Under the stated rule, **1 wall-clock hour on L4x4 = 2 quota-hours**. Therefore:

~~~
30 quota-h/week  ÷  2  =  15 L4x4 wall-hours/week  =  900 wall-minutes/week
900 wall-min  ÷  720 wall-min/session  =  1.25 L4x4 sessions/week
~~~

**The project gets 1.25 L4x4 sessions per week.** Everything in §6 is derived from that single line.

> **Quota-calibration probe — run this first (NB0b).** The 2× multiplier is taken as given, but Kaggle's accounting has historically differed per accelerator. Before committing to the 6-week schedule: (1) read the quota counter on the account page; (2) run a **15-minute** L4x4 notebook that does nothing but `nvidia-smi -L` and one 100-token generation; (3) read the counter again; (4) repeat for a 15-minute TPU v5e-8 notebook and a 15-minute CPU notebook. Record `delta_quota_minutes / wall_minutes` for each in `evidence/calibration/kaggle_quota_calibration.json`. If the L4x4 multiplier is not 2.0, substitute the measured value into §6.2. **If the TPU consumes the same pool, NB7 must be re-budgeted against the L4x4 pool** — this is the single largest quota risk in the plan.

### 1.2 Two corrections to the computational plan (derived here)

**Correction 1 — the scored per-task budget is ~6 minutes, not 8–12.**

~~~
scored global budget T   = 12 h = 43,200 s
scored task count N      ~ 120  (58 public + ~62 private, evaluated in ONE sequential run)
t_i >= t_setup           (offline pip install + baseline commit, per task)
per-task allowance       = 43,200 / 120 = 360 s = 6.0 min
~~~

Plan §6.3 says the broad pass runs `at ~8–12 min on all tasks`. 12 min × 120 tasks = **24 h**, double the hard cap. **That line is void.** `max_time_minutes` must satisfy `max_time_minutes × N_expected ≤ 720` with margin — i.e. **≤ 5.5 min/task at N=120** — and the local grader must be run under the *same* cap or its estimates are not transferable to the scorer.

**Correction 2 — at the scorer's sequential concurrency the per-task output-token budget is ~6–8 k tokens.**

~~~
per-task allowance          = 360 s
minus sandbox setup t_setup = 60-120 s   (measured in NB2)
minus tool execution        = 30-90 s    (measured in NB2)
remaining for LLM time      = 150-270 s
single-stream decode on 4xL4= 25-40 tok/s   (batched aggregate is 3-6x higher; the scorer is SEQUENTIAL)
=> scored output budget     = 3,750 - 10,800 tokens per task, centre ~7 k
~~~

Consequence: **every local arm must be evaluated under a per-task cap near 360 s and an output cap near 8 k tokens.** An arm that wins at 20 k output tokens per task has not won — it has bought tokens the scorer will not give it. This is why `T_out` is a first-class experimental variable in Phase 1a, not a constant.

### 1.3 The throughput model (the only cost model in this project)

| Symbol | Meaning | How obtained | Nominal start value |
|---|---|---|---|
| `N_task` | tasks in the dev set | 129 real public; 1,000 synthetic | 129 / 1,000 |
| `k` | repeats per task per arm | design choice | 1 / 2 / 4 / 8 |
| `T_out` | **mean completion tokens per task-rollout, summed over every LLM call in the task** | measured from the run ledger (`completion_tokens`) | 12,000 baseline; 8,000 target after Phase 1a; 4,000 synthetic |
| `T_in` | mean prompt tokens per rollout (summed over calls) | run ledger (`prompt_tokens`) | 8–20× `T_out`; **amortised to near zero by prefix caching** |
| `rho` | **aggregate output decode throughput of the whole L4x4 session, tok/s, under B=8–16 concurrent agent sessions** | measured in NB1 against `:8000/metrics` | 60 / **120** / 240 (sensitivity) |
| `W` | usable wall-clock per session | 720 − overhead | **630 min = 37,800 s** |
| `OV` | session overhead (attach, model load, sandbox load, wheel install, save) | measured in NB1 | 55 min cold, 30 min warm-resume |

~~~
R        = rho * W / T_out                # rollouts completed per L4x4 session
E_arm    = 2 * (n*k*T_out) / (rho*3600)   # quota-hours for one arm (the 2 is the L4x4 multiplier)
MDE(k,N) = sqrt(3.9245 / (k*N))           # 80% power, alpha=0.05 two-sided, paired t on per-task rates
~~~

**The entire project budget in one number.** To the paper deadline (12 Nov 2026, +31 days ≈ 4.43 weeks):

~~~
4.43 weeks * 30 quota-h  =  133 quota-h  =  66.5 L4x4 wall-h
minus ~17% session overhead  ->  55 usable GPU-hours
55 h * 3600 s * 120 tok/s  =  23.8 M output tokens
23.8 M / 8,000 tok  =  ~2,980 rollouts at the 8 k target
23.8 M / 4,000 tok  =  ~5,950 rollouts on short synthetic tasks
~~~

> **Headline constraint: the entire pre-paper GPU budget is ~3,000 eight-thousand-token rollouts — about 4.3 arms of (129 tasks × k=8), and nothing else.** Every experiment in §6.6 is rationed against this. Compute is not a constraint; *quota* is.

### 1.4 Offline-first rule and the staging topology

L4x4 notebooks have **internet disabled**. Nothing may be downloaded inside them. The project therefore runs on a strict three-tier topology:

~~~
TIER S  (staging, internet ON, CPU -- workstation or a non-competition Kaggle notebook)
        acquires: the pinned HF checkpoint -> Kaggle Model; the wheelhouse; the
        swebench-sandbox image (docker save -> tar); the four public repo snapshots.
        publishes: private Kaggle Datasets / Models, each with a sha256 manifest.
             |
             v   (one-way, pinned by dataset VERSION)
TIER R  (runtime, internet OFF, L4x4 or CPU)
        attaches pinned datasets by version, never by :latest.
        writes only to /kaggle/working, which becomes the notebook version OUTPUT.
             |
             v
TIER F  (flush, internet ON, CPU)
        reads the previous notebook OUTPUT, appends it to the private dataset
        gamma4/runledger, and versions it. TIER R attaches that version next session.
~~~

**Rules.** (1) Every Tier-R notebook declares inputs with an explicit dataset version. (2) Every Tier-R notebook asserts the sha256 manifest of every input at cell 1 and aborts on mismatch. (3) No Tier-R notebook writes outside `/kaggle/working`. (4) Tier-S artifacts are immutable once published; a change creates a new dataset version *and* a new fingerprint.

---

## 2. Shared conventions (read before building any notebook)

### 2.1 Directory layout inside every Tier-R notebook

~~~
/kaggle/input/                         # read-only; datasets attached BY VERSION
  gamma4-competition-data/<ver>/       # tasks.jsonl, snapshots/, graphs/, embeddings/
  gamma4-wheelhouse/<ver>/             # the pinned wheel set
  gamma4-graphs-repaired/<ver>/        # NB0 output
  gamma4-sandbox-image/<ver>/          # swebench-sandbox.tar (docker save)
  gamma4-vllm-cache/<ver>/             # /root/.cache/vllm + torch + triton
  gamma4-sp-cache/<ver>/               # pre-built sp_base.tar for /tmp/swegemma_sp_cache_v8/
  gamma4-runledger/<ver>/              # the resume store (see 2.4)
  gamma4-synth-dev/<ver>/              # NB3 synthetic dev set
  gamma4-adapter-<name>/<ver>/         # PEFT adapter directory

/kaggle/working/                       # persisted as this notebook version OUTPUT
  ckpt/state.json                      # {phase, queue_hash, completed_count, last_rollout_key}
  ckpt/queue.jsonl                     # the immutable work queue for this phase
  ckpt/runs.jsonl                      # one line per COMPLETED rollout
  ckpt/attempts.jsonl                  # one line per ATTEMPT incl. failed/errored/skipped
  ckpt/trajectories/<rollout_key>.jsonl
  ckpt/patches/<rollout_key>.diff
  ckpt/cache/graders/<verdict_key>.json
  ckpt/cache/retrieval/<task_id>.json
  ckpt/cache/emb/<repo>@<commit>.npz
  ckpt/evidence/<task_id>.json         # frozen localisation output, shared by all packaging arms
  profiles/{wheel_fp,integrity,serving_profile,config}.json
  armresults/                          # filled by NB10
  submission/                          # filled by NB9
~~~

### 2.2 Identifiers and fingerprints

Computed once per session, written to `profiles/config.json`, attached to **every** run record, and printed in bold in the notebook's final cell.

| Fingerprint | Definition | Why |
|---|---|---|
| `wheel_fp` | `sha256` of the sorted lines `filename|size|sha256` for every wheel in the wheelhouse | the wheelhouse mutates between builds, sometimes without a version bump ([harness.md](../harness/harness.md) §0.8); a rule measured on one build expires with the next |
| `server_fp` | `sha256` of (vllm version, torch version, driver, TP size, `max_model_len`, parsers, checkpoint revision, adapter list) | the serving config is part of the treatment, not a constant |
| `graph_fp` | `sha256` of the repaired graph+embedding manifest | the 0-byte repair must be verifiable as done |
| `tasks_fp` | `sha256` of `tasks.jsonl` + the ordered instance-id list | detects a data refresh |
| `config_hash` | `sha256` of the canonical JSON of the arm's full treatment vector | the arm identity |
| `sandbox_fp` | docker image digest of `swebench-sandbox:latest` | verification is only reproducible against a digest |
| `code_fp` | git commit of this project's own notebook/config code | notebook versions are the units we hand-edit |

`rollout_key = sha256(task_id + '|' + arm_id + '|' + k + '|' + config_hash + '|' + seed + '|' + wheel_fp + '|' + server_fp)`

**Cache keys** (deterministic operations, cached across sessions forever):

* `verdict_key   = sha256(task_id + patch_sha256 + sandbox_fp + wheel_fp)`
* `retrieval_key = sha256(task_id + retrieval_config_hash + graph_fp)`
* `emb_key       = sha256(repo + '@' + base_commit + encoder_sha)`

### 2.3 The run record (one JSON object per line in `ckpt/runs.jsonl`)

~~~json
{
  "rollout_key": "...", "task_id": "rich_3894", "repo": "rich", "base_commit": "...",
  "arm_id": "ctrl_v3", "k_index": 3, "seed": 1234,
  "config_hash": "...", "wheel_fp": "...", "server_fp": "...", "graph_fp": "...",
  "session_id": "nb5-2026-10-20-01", "started_at": "...", "ended_at": "...",
  "status": "ok",
  "llm_calls": 27, "tool_calls": 31, "turns": 27,
  "out_of_enum_tool_calls": 0, "schema_invalid_args": 1, "empty_arg_calls": 0,
  "prompt_tokens": 214553, "completion_tokens": 11842,
  "ttft_ms_mean": 480.2, "decode_tps_mean": 27.4, "prefix_cache_hit_rate": 0.71,
  "compaction_events": 2, "max_context_tokens_seen": 29410,
  "wall_seconds": 412.6, "setup_seconds": 84.1, "llm_seconds": 291.0, "tool_seconds": 37.5,
  "patch_bytes": 1421, "patch_files_changed": 2, "patch_sha256": "...",
  "submitted_via": "submit_patch", "py_compile_ok": true,
  "evidence_files": ["rich/console.py"], "evidence_tokens": 6120,
  "gold_file_in_evidence": true, "gold_file_rank": 2,
  "resolved": true, "verdict_source": "local_grader", "verdict_key": "...",
  "budget_seconds_remaining": 412.0
}
~~~

`status` is one of `ok | error | timeout | tool_limit | llm_limit | skipped | crashed`.

**`ckpt/attempts.jsonl` gets a line for every attempt, including retries of the same key.** This is the Revision 2 §R2.3 **run ledger / rollout card** requirement; it is populated automatically, never written afterwards.

### 2.4 The run ledger and the rollout card

`armresults/rollout_card_<arm_id>.md` is generated by NB10 from `runs.jsonl` + `attempts.jsonl` and must contain, per arm: `N_task`, `k`, attempts, completions, errors by class, timeouts, skips, mean `T_out`, mean `T_in`, mean wall, `sum(t_i)` against the 720 min scored cap, resolved rate with **Wilson 95%** and a 10,000-sample paired bootstrap CI, the **median** configuration score for any sweep, `n_eff` (tasks with ≥ 1 pass and ≥ 1 fail across arms), the discordant counts `fixed`/`broke`, exact McNemar p, and the selection-adjustment note (how many configurations were tried and the estimated optimism).

### 2.5 The eight known traps and the guard for each

| # | Trap | Guard (where enforced) |
|---|---|---|
| 1 | `/tmp/swegemma_sp_cache_v8/` is keyed **by filename only**; a changed wheel set silently reuses the old sandbox base | NB0 computes `wheel_fp`; every eval session compares the recorded `wheel_fp` to the live one and `rm -rf` the directory if they differ; the pre-built tarball is restored from `gamma4-sp-cache` |
| 2 | 129/256 graph files and 129/256 embedding files are **0-byte** (the zip lost the hard links) | NB0 repairs from the readable sibling of the same `base_commit`; every session asserts `min(size) > 100` for **both** sets |
| 3 | Graph/embedding tools **silently disable below 100 bytes** | same assertion; on failure the notebook **aborts** rather than continuing with dead tools |
| 4 | The wheelhouse **mutates** between versions with no version bump | `wheel_fp` in every run record; a changed `wheel_fp` invalidates cached verdicts and forces a canary re-run |
| 5 | `swegemma eval` **ignores** the submission's `eval_config.yaml` | all budgets are passed as CLI flags to the local grader; `eval_config.yaml` affects only the scored run |
| 6 | Omitting `--max-turns` means no turn budget plus an internal **500-LLM-call** fallback | always pass `--max-turns` explicitly and log the effective value |
| 7 | An **undeclared tool name ends the task and discards the patch** | NB9 asserts every tool-name string in any prompt/YAML is in the 9-tool enum; NB5 logs `out_of_enum_tool_calls` per rollout |
| 8 | `run_skill_script` with a **list-typed** `file_path` raises and kills the task with an empty patch (~3% of tasks) | prompt rule: never make a skill script the first action; NB5 logs `status` and NB10 classifies these as `sandbox_execution_error` |

---

## 3. Notebook inventory

| NB | Name | Purpose | Inputs (datasets / models) | Accelerator | Runtime | Artifacts written |
|---|---|---|---|---|---|---|
| **NB0** | Data repair & integrity | repair the 0-byte graph/embedding siblings; fingerprint the wheelhouse, task file and sandbox image; emit the pinned manifest and immutable task list | competition data; `gamma4-wheelhouse` | **CPU** | 25–45 min | `gamma4-graphs-repaired` v1; `gamma4-sp-cache` v1; `profiles/{integrity,wheel_fp,tasks}.json`; `evidence/calibration/kaggle_quota_calibration.json` |
| **NB1** | Model server bring-up & serving calibration | start vLLM on the pinned config; smoke-test tool calling; **measure `rho`, `OV`, TTFT, prefix-cache hit rate, VRAM headroom**; select the replica topology | competition data; Model `gemma-4-31b-it-qat-w4a16-ct`; `gamma4-vllm-cache`; `gamma4-wheelhouse` | **L4x4** | 75–100 min | `profiles/serving_profile.json`; `gamma4-vllm-cache` v(n+1); `nb1_metrics.parquet`; `nb1_determinism.json` |
| **NB2** | Honest local grader + gold-patch control | establish the **true local ceiling**; exclude gold-failing and empty-patch-resolving tasks; measure `t_setup` | competition data; `gamma4-sandbox-image`; `gamma4-graphs-repaired`; `gamma4-sp-cache`; `gamma4-wheelhouse` | **CPU** (docker) | 2 × 720 min | `usable_tasks.json`; `ceiling.json`; `gold_control_run{1,2}.parquet`; `ckpt/cache/graders/` |
| **NB3** | Synthetic dev-set generation | Phase-0 deliverable: inject executable bugs into the 4 public repos; keep only **test-verified** tasks; reach 1,000 | competition data; `gamma4-sandbox-image`; snapshots | **CPU** (docker) | 2–4 × 720 min | `gamma4-synth-dev` v1 (tasks, mutations, verified patches, FAIL_TO_PASS) |
| **NB4** | Localisation benchmark (the **L** gate) | recall@1/5/10 of the gold-touched file and function for five retrieval configs (first-grep; grep+BM25; RRF; shipped graph+embeddings; repaired graph; + LLM query expansion) | competition data; `gamma4-graphs-repaired`; `usable_tasks.json`; the model server **only** for the expansion arm | **CPU** + **0.05 L4x4 session** | 45–90 min CPU | `armresults/localisation.csv`; `ckpt/cache/retrieval/`; `armresults/localisation_negative_result.json` |
| **NB5** | Evidence-packaging ablation (**primary paper experiment**) | at a **fixed** localisation output, vary ordering / compression / window occupancy / step cap; measure the paired resolve-rate delta at fixed total wall clock | `gamma4-synth-dev` (primary) + 129 real tasks (confirmatory); `usable_tasks.json`; model server; `gamma4-vllm-cache` | **L4x4** | 1–2 sessions per arm block | `ckpt/runs.jsonl`; `armresults/packaging.csv`; `armresults/rollout_card_<arm>.md`; new `gamma4-runledger` version |
| **NB6** | Budget-allocation experiments (the **A** problem) | two-phase broad→depth schedule; per-task deadline; forced submit; sample sweep `m ∈ {1,2,4,8}`; the resolved-vs-k saturation curve and the displaced-task cost | `ckpt/runs.jsonl` from NB5 (control arm shared); model server | **L4x4** | 1–2 sessions | `armresults/allocation.csv`; `armresults/saturation_curve.csv`; `armresults/displaced_tasks.csv` |
| **NB7** | LoRA SFT | train rank-≤16, partial-coverage adapters on the verified replay store (SRFT/PAFT masking); 1–3 epochs | `ckpt/trajectories/` + `ckpt/cache/graders/`; `gemma-4-31B-it-qat-q4_0-unquantized` (TPU) or the packed int4 checkpoint (L4x4) | **TPU v5e-8** preferred, else **L4x4** | TPU 1–3 × 720 min; L4x4 ≈ 14 wall-h per 2 k trajectories | `gamma4-adapter-<name>` v1; `armresults/sft_curve.csv`; `armresults/gradnorm.csv` |
| **NB8** | Adapter canary & determinism gate | prove the adapter loads onto the **shipped** w4a16-ct base in the scorer's engine; changes logits; is deterministic across two restarts at temp 0; survives a 28 k-token prompt | `gamma4-adapter-<name>`; Model `gemma-4-31b-it-qat-w4a16-ct`; `gamma4-vllm-cache` | **L4x4** | 60–90 min | `armresults/canary_<adapter>.json` (PASS/FAIL); `nb8_logit_delta.parquet` |
| **NB9** | Submission packaging + validation | build `submission.zip`; run the full local mirror of the organiser's validator; compute the budget arithmetic | `agent.yaml`, `eval_config.yaml`, skills, adapter; the pinned wheelhouse | **CPU** | 10–20 min | `submission/submission.zip`; `submission/validation.json`; `submission/budget_check.json` |
| **NB10** | Analysis, run ledger & resume driver | generate the work queue; dedupe against the ledger; emit rollout cards; run the paired statistics; emit the next session's plan | `gamma4-runledger`; all `armresults/*` | **CPU** | 20–40 min | `armresults/*.md|.csv|.png`; `ckpt/queue.jsonl`; `ckpt/state.json`; new `gamma4-runledger` version |

**Pairing of physical notebooks.** NB5 and NB6 are the same driver with a different arm matrix (`PHASE=packaging` / `PHASE=allocation`). NB7 has a `BACKEND=tpu|l4` switch. Build each driver once.

---

## 4. Per-notebook specification

### NB0 — Data repair, integrity and fingerprinting

**Purpose.** Make the shipped artefacts trustworthy and freeze them. Nothing downstream may read the raw competition data directly; every later notebook reads NB0's published outputs. This removes traps 1–4 from every downstream run.

**Accelerator:** CPU. **Runtime:** 25–45 min, single session, no checkpoints needed.

**Key cells, in order**

1. **Mount + manifest.** Assert the competition data version and the `gamma4-wheelhouse` version. Write `profiles/inputs.json` with `{dataset, version, sha256_of_file_list}` for each input.
2. **Task file.** `load_tasks()` → `tasks.jsonl`. Record `n_tasks`, the per-`repo` histogram (expect **4 repositories**), and the ordered instance-id list. `tasks_fp = sha256(canonical jsonl)`. Assert `n_tasks == 129` unless the organiser refreshed the data; if it changed, abort and re-run NB2.
3. **Wheelhouse fingerprint.** For every wheel: `filename|os.path.getsize|sha256`. Sort, join, hash → `wheel_fp` (its 8-hex suffix names the dataset). Write `profiles/wheel_fp.json` with the full per-wheel table and print the version table for `swegemma`, `adk-submission`, `adk-eval-core`, `google-adk`, `google-genai`, `vllm`.
4. **Graph/embedding repair.** For each 0-byte file:
   * parse `instance_id` from the filename; look up `(repo, base_commit)` in `tasks.jsonl`;
   * collect the group of all files sharing that `(repo, base_commit)`;
   * **assert the group contains exactly one non-empty member** (if 0 or >1, abort and dump the group);
   * `shutil.copyfile(readable, empty)` for every empty member;
   * assert byte-identity by `sha256` and `size > 100`;
   * append `{target, source, sha256}` to `profiles/integrity.json`.
5. **Post-repair assertion (gate).** `min(size)` > 100 bytes across **all 256 graph and 256 embedding files**, and every task in `tasks.jsonl` has both files present. **If this cell raises, stop** — do not publish a half-repaired dataset.
6. **Coverage cross-check.** Parse each repaired graph: assert `directed==True`, `multigraph==True`; count nodes, edges, edge types; count `async def` nodes (expected **0**). Record per-repo node counts. Any deviation from [harness.md](../harness/harness.md) §5.1 is a finding to log, not an abort.
7. **Sandbox image.** In the staging tier: `docker build` from `docker/Dockerfile.sandbox`, then `docker save swebench-sandbox:latest -o swebench-sandbox.tar`; capture `docker inspect --format '{{.Id}}'` → `sandbox_fp`. Otherwise verify a pre-supplied tar with `docker load` + digest match. Publish `gamma4-sandbox-image`.
8. **Pre-build the sandbox cache.** Create `/tmp/swegemma_sp_cache_v8/`, build `sp_base.tar` **once**, and copy it plus a `wheel_fp` stamp into the output. Publish `gamma4-sp-cache`. Downstream sessions restore instead of rebuilding (saves 5–15 min per session).
9. **Publish.** `gamma4-graphs-repaired` v1 = `graphs/`, `embeddings/`, `manifest.json` (`graph_fp`, per-file sha256, counts), `tasks.jsonl`. Publish `profiles/`. Print `wheel_fp`, `graph_fp`, `tasks_fp`, `sandbox_fp` in bold.

**Metrics logged** (`profiles/integrity.json`): `n_tasks`, `n_repos`, `graph_files_total/empty/repaired`, `embedding_files_total/empty/repaired`, `min_graph_bytes`, `min_embedding_bytes`, `repair_groups`, `repair_conflicts`, `graph_fp`, `emb_fp`, `wheel_count`, `wheel_fp`, `sandbox_fp`, `sp_cache_bytes`, `wall_minutes`.

**Exit gate:** `repair_conflicts == 0` and `min_*_bytes > 100` and `graph_files_total == 256`. Otherwise **stop the project and escalate** — every local measurement below would be invalid.

---

### NB1 — Model server bring-up and serving calibration

**Purpose.** Prove the pinned checkpoint serves on 4×L4 in the *scorer's* configuration, and measure the three constants (`rho`, `OV`, `T_out` pilot) that every budget in §6 depends on.

**Accelerator:** L4x4. **Runtime:** 75–100 min (0.14 of a weekly session). This is the highest-value calibration run in the schedule.

**Key cells, in order**

1. `nvidia-smi -L`; assert **4 × L4, 24 GB each**. Assert `torch.cuda.is_bf16_supported()`. Record driver, CUDA, PyTorch and vLLM versions into `server_fp`.
2. **Gate.** Assert `min(repaired bytes) > 100`. Assert the live `wheel_fp` equals `profiles/wheel_fp.json`; if not, `rm -rf /tmp/swegemma_sp_cache_v8/` and restore from `gamma4-sp-cache` **only if its stamp matches**, else abort.
3. **Restore compile caches.** `rsync` `gamma4-vllm-cache` → `/root/.cache/{vllm,torch,triton}`. Export `VLLM_CACHE_ROOT=/kaggle/working/vllm_cache` for anything new.
4. **Launch vLLM** exactly as pinned:

~~~
vllm serve $CKPT \
  --served-model-name gemma-4-31b-it-qat-w4a16-ct \
  --tensor-parallel-size 4 \
  --max-model-len 32768 \
  --dtype bfloat16 \
  --gpu-memory-utilization 0.90 \
  --enable-auto-tool-choice --tool-call-parser gemma4 --reasoning-parser gemma4 \
  --enable-prefix-caching \
  --limit-mm-per-prompt '{"image": 0}' \
  --enable-lora --max-loras 8 --max-lora-rank 128 \
  --startup-timeout 1200
~~~

   Log `startup_seconds`. If TP=4 OOMs, fall back to **two independent TP=2 replicas** (ports 8000/8001) and record which topology actually ran.
5. **Topology decision cell.** For each candidate (`tp4`, `tp2x2`, `tp1x4`): served?, weight VRAM/GPU, KV headroom at 32,768 tokens, `max_num_seqs`. Rule: pick `tp4` if it serves, else `tp2x2`. **The scorer uses TP=4**; any deviation is a local-dev proxy and is flagged as such in every downstream report.
6. **Tool-call smoke test.** One request with a 3-tool schema through the `gemma4` parser. Assert it parses to a valid `{name, arguments}` with `name` in the declared set. Save the raw response to `nb1_toolcall_smoke.json`.
7. **Prompt-format test.** A 12 k-token representative agent prompt must return 200 and a completion; then a **28 k-token** prompt. This detects the reported KV collapse. Record `ok_12k`, `ok_28k`, `ttft_ms` and the exact prompt lengths.
8. **`T_out` pilot.** Run 3 real tasks end-to-end at concurrency 1 and 2 tasks at concurrency 16. From the ledger record `T_out`, `T_in`, `llm_calls`, `wall_seconds`, `setup_seconds`; extrapolate and write `profiles/serving_profile.json`.
9. **`rho` calibration.** With the server up, fire B ∈ {1, 2, 4, 8, 16, 24} concurrent completions of ~512 output tokens over **agent-shaped prompts with a shared long prefix**, 3 rounds each. Read `vllm:avg_generation_throughput_toks_per_s` from `:8000/metrics`. Fit `rho(B)` and record the **plateau** as `rho`. Short synthetic prompts will flatter the number; do not use them.
10. **Prefix-cache test.** Send the same repo-map prefix 5 times, then a different one; record `vllm:prefix_cache_hit_rate` after each. Assert the repeated-prefix hit rate is > 0.5. If not, prefix caching is not working and the whole cost model shifts.
11. **Determinism probe.** Same prompt, `temperature=0`, `seed=0`, twice within the process and once **after a full server restart**. Record byte-equality — this is the baseline the adapter canary compares against.
12. **Persist.** Copy `/root/.cache/vllm` back out; publish `gamma4-vllm-cache` v(n+1) and `profiles/serving_profile.json`.

**Metrics logged** (`nb1_metrics.parquet`, one row per measurement): `startup_seconds`, `topology`, `vram_weights_gb`, `vram_kv_gb`, `max_num_seqs`, `ttft_ms_p50/p95`, `decode_tps_stream` (B=1), `rho` (plateau aggregate), `prefix_cache_hit_rate`, `toolcall_parse_ok`, `ok_12k`, `ok_28k`, `determinism_within`, `determinism_across_restart`, `T_out_pilot`, `T_in_pilot`, `setup_seconds`, `OV`.

**Exit gate:** all four of `rho`, `OV`, `T_out_pilot`, `prefix_cache_hit_rate` recorded. Without `rho` the weekly plan cannot be re-budgeted and no experiment may start.

---

### NB2 — Honest local grader and gold-patch control

**Purpose.** Establish the *true local ceiling* and the usable task list, and make verification a cacheable, GPU-free operation. Produces the denominator every resolve rate is reported against.

**Accelerator:** CPU with docker. **Runtime:** 2 sessions of 720 min, written as a resumable queue.

**Key cells, in order**

1. `docker load` the sandbox tar; assert `docker inspect --format '{{.Id}}'` equals the recorded `sandbox_fp`. Restore `/tmp/swegemma_sp_cache_v8/` from `gamma4-sp-cache` only if its stamp matches `wheel_fp`; otherwise delete the directory first.
2. **Work queue.** One entry per task in `tasks.jsonl`. Scan `ckpt/cache/graders/` for existing `verdict_key`s and skip completed entries — the resume is idempotent.
3. **Gold-patch control.** Per task, in a fresh container: restore protected test files; apply the gold `patch` then the gold `test_patch`; run the FAIL_TO_PASS and PASS_TO_PASS node ids. Record `{task_id, applies, fail_to_pass_all_green, pass_to_pass_all_green, setup_seconds, pytest_seconds, error_class}`. Use the CLI's `--skip-agent-patch` path if the pinned `swegemma` exposes it; otherwise build a **gold-agent shim** — an `agent.yaml` whose only tools are `write_file` and `submit_patch`, driven by a fixed two-step script that writes the gold patch. The shim exercises the real extraction path, which is what we want.
4. **Empty-patch control.** Run the entire suite with **no** patch and mark every task that resolves anyway. The known four are `requests_7309`, `requests_7315`, `requests_7427`, `rich_3468`. They are excluded from **every** denominator in the project and the exclusion is stated in the paper.
5. **`usable_tasks.json`** = `tasks − gold_failures − empty_patch_resolvers`. Expected: the gold control reproduces the known **~43/129** local ceiling, so `n_usable` is well below 129. Write `{n_tasks, n_gold_pass, n_gold_fail, n_empty_resolvers, n_usable, usable_ids, excluded:[{id, reason}]}`.
6. **Stability check.** Re-run the gold control, forcing a fresh run of 15 tasks, and assert the usable list is **identical**. Record `usable_list_stable=true`. This is the plan's §6.1 success gate.
7. **Timing extraction.** Compute the distribution of `setup_seconds` (= `t_setup`). This constant feeds Correction 2 (§1.2) and the `max_time_minutes` choice in NB9.
8. **Grader library.** Emit a notebook-local helper `grade(task_id, patch) -> verdict` that consults `ckpt/cache/graders/<verdict_key>.json` first. Every downstream resolve number is produced by this function, so the definition of *resolved* is single-sourced.
9. **Publish** `usable_tasks.json`, `ceiling.json`, `gold_control_run{1,2}.parquet` and the filled `ckpt/cache/graders/` into `gamma4-runledger`.

**Metrics logged:** `n_gold_pass`, `n_gold_fail`, `n_empty_resolvers`, `n_usable`, `ceiling_rate = n_gold_pass / n_usable`, `t_setup_p50/p90`, `pytest_seconds_p50/p90`, `docker_image_digest`, `cache_hits`, `wall_minutes_per_100_tasks`.

**Exit gate:** `usable_list_stable == true` **and** `n_gold_pass / 129` within 3 pp of the reported ~43/129. If not, the sandbox or the wheel set is wrong — fix it before running any experiment.

---

### NB3 — Synthetic dev set (Phase-0 deliverable, Revision 2 §R2.3)

**Purpose.** Build the 1,000-task test-verified synthetic dev set. It is the **cheap screening device**, and it exists because 129 tasks cannot resolve a 3–6 pp effect at any affordable `k`.

**Accelerator:** CPU with docker. **Runtime:** 2–4 sessions of 720 min, resumable.

**Key cells, in order**

1. For each of the 4 public repos, check out `base_commit` into a scratch tree. Enumerate candidate mutation sites with `ast` over the repo's own source, excluding tests, `__init__` re-exports, and anything not covered by at least one existing test file.
2. **Bug injection** (SWE-smith style), one mutation per task, from a fixed seeded catalogue: invert a boolean return; off-by-one a bound; swap argument order; drop a `None` guard; replace `==` with `is`; change an exception type; change a default value. Record the exact mutation as a reversible diff.
3. **Test verification (the filter that matters).** Per candidate: apply the mutation, run the *existing* suite, and keep the task **only if** (a) at least one test fails after the mutation, (b) that same test passes on the clean tree, (c) the full clean suite is green. This is the *test-verified only* rule from §R2.3 and it is non-negotiable — a synthetic set with flaky or unverifiable oracles is worse than no set at all.
4. **Task record.** One JSONL line per task in the **same schema** as `tasks.jsonl`, with `FAIL_TO_PASS` from the verification run, `PASS_TO_PASS` from the clean-suite run minus the failing set, a template-generated issue text (no LLM needed), and a `snapshot` pointing at the mutated base commit. Cap node ids per task at 8 to keep verification cheap.
5. **Difficulty stratification.** Per task record `n_fail_to_pass`, `n_pass_to_pass`, `files_touched`, `lines_changed`, `mutation_class`, `repo`. Stratify into easy / medium / hard so screening arms can be balanced across strata.
6. **Gold control.** Run NB2's gold-patch control over the synthetic set and **assert the ceiling is 100%** — unlike the real set, the synthetic oracle is exact by construction. Drop any task whose gold patch does not resolve.
7. **Publish** `gamma4-synth-dev` v1: `tasks.jsonl`, `snapshots/`, `gold_patches/`, `manifest.json` with `synth_fp`.

**Metrics logged:** `n_candidates`, `n_injected`, `n_verified`, `n_final`, `verify_reject_reasons` (histogram), `mutation_class` histogram, `repo` histogram, `difficulty` histogram, `gold_ceiling`, `mean_fail_to_pass`, `wall_minutes`. The three numbers the paper needs are **`n_final=1000`, `gold_ceiling=1.0`, `verify_reject_reasons`**.

**Exit gate:** `n_final >= 800` and `gold_ceiling == 1.0`. If `n_final < 800`, widen the mutation catalogue; do not lower the bar.

---

### NB4 — Localisation benchmark (the **L** gate, Revision 2 §R2.1)

**Purpose.** Decide whether localisation is a gate to *clear* or a problem to *solve*. Per §R2.5(2) the expected outcome is that it is a gate, and the deliverable is the **negative result** on the shipped embeddings. It costs ~0.05 GPU sessions, making it the cheapest paper-grade experiment in the project.

**Accelerator:** CPU; **0.05 L4x4 session** only for config (e). **Runtime:** 45–90 min CPU.

**Key cells, in order**

1. **Ground truth.** For each usable task, the set of files touched by the **gold patch** and the set of defined symbols whose body it changes. Read from the gold patch, never from the test patch.
2. **Config (a) first-identifier grep.** Extract identifiers from the issue text (backticked spans, CamelCase, snake_case, traceback paths, exception names); `grep -rn` in priority order; rank files by first-hit rank.
3. **Config (b) grep + BM25.** Build a BM25 index over the file-and-symbol corpus (node `text` from the graph files); fuse with the grep signal by weighted reciprocal rank fusion.
4. **Config (c) shipped graph + embeddings as-is**, computed on the **unrepaired** files so the 0-byte starvation is *measured* rather than assumed. Report how many tasks have a dead graph, and recall both over the surviving subset and over all tasks.
5. **Config (d) repaired graph.** Add **import edges** and **containment edges** (currently `calls` is the only edge type); recover **`async def` nodes** from source (they are absent from the shipped graph); re-embed with a named encoder and record `encoder_sha`. Cache embeddings under `emb_key`.
6. **Config (e) + LLM query expansion** — the only GPU-using cell (~0.05 session). The model converts the issue into (i) exact symbol candidates and (ii) an expansion list of related APIs — **expansion, never paraphrase-rewriting** (per §R2.2 rank 4). Feed the expanded lexical seeds into config (d).
7. **Scoring.** `recall@1/5/10` and `MRR` against (i) gold-touched **files** and (ii) gold-changed **functions**. Record `evidence_tokens` for every config — a config that wins on recall but blows the context budget has not won.
8. **Graph-damage measurement.** Quantify how broken the shipped graph is: dead-task fraction on raw files; missing nodes versus an `ast` census; the `async` missing fraction; mean random-pair cosine in the shipped 256-d space; distinct-vector fraction. These are the deltas the paper reports.
9. **Write** `armresults/localisation.csv` and `armresults/localisation_negative_result.json`.

**Metrics logged:** per config × per target: `recall@1`, `recall@5`, `recall@10`, `mrr`, `evidence_tokens_mean`, `n_tasks_scored`; plus `graph_dead_task_fraction`, `async_missing_fraction`, `embedding_mean_pairwise_cosine`, `embedding_distinct_fraction`.

**Exit gate (a ruling, not a pass/fail):** if config (d) file-hit ≥ **85%**, the L gate is **cleared** — freeze localisation, spend no more GPU on it, and record that as a finding. If plain grep+BM25 is already ≥ 90%, execute §R2.5(2) and **drop Phase 2 entirely**.

---

### NB5 — Evidence-packaging ablation (primary paper experiment, Revision 2 rank 2)

**Purpose.** At a **fixed** localisation output `E_i`, vary only how `E_i` is packaged into the window and measure the paired resolve-rate delta at fixed total wall clock. The literature says this is unstudied for 4-bit models, and it carries the second-largest expected effect in §R2.2.

**Accelerator:** L4x4. **Runtime:** 1–2 sessions per arm block, written as a bounded resumable work-queue driver.

**Key cells, in order**

1. **Resume + gates.** Attach `gamma4-runledger` (pinned version) and the previous notebook output. Assert `wheel_fp`, `graph_fp`, `tasks_fp`. Start the model server with the **exact NB1 `server_fp`**. Assert all >100-byte gates. Restore the compile cache.
2. **Build the queue.** `queue.jsonl` = one line per `rollout_key` for the phase's arm matrix, generated deterministically from `(tasks, arms, k, seeds)`, sorted by `(arm_id, task_id, k_index)`. Drop every key already `status=ok` in `runs.jsonl`. Write `ckpt/state.json` with `queue_hash`.
3. **Arm matrix (packaging).** All arms share an **identical** evidence set per task, frozen once to `ckpt/evidence/<task_id>.json` by the winning localiser. Only the packaging differs:

| Arm | Treatment |
|---|---|
| `pkg_ctrl` | query at the top only; naive concatenation; fill the window |
| `pkg_bookend` | identical content, with the **query restated at the top and at the bottom** |
| `pkg_compress` | structural compaction (signatures + changed regions, not whole files), repos ordered by relevance |
| `pkg_occ50` | as control but the evidence block is capped at **≤ 50% window occupancy**, the remainder reserved for the trajectory |
| `pkg_combined` | bookend + structural compaction + ≤ 50% occupancy |

   **Format-discipline arms (Phase 1a)** co-run for free because they touch only the prompt layer: `fmt_ctrl`, `fmt_enum` (pre-dispatch tool-name validator + an explicit *do not invent tool names* rule), `fmt_oneturn` (one call per turn), `fmt_all`.
4. **Run loop.** Per queue entry: start a sandbox container; run the agent with the CLI budgets; capture the trajectory; `submit_patch()`; then `grade()`. **Hard per-task `max_time_minutes` = min(360, budget/5.5)** and an explicit `--max-turns`. Log the full run record (§2.3). Append atomically (write `.tmp` → `fsync` → `os.replace`).
5. **Bounded-session guard.** Before each rollout: `if now + 1.35*ewma_rollout_seconds > DEADLINE: break`, with `DEADLINE = session_start + 600 min`. On break, write `state.json`, flush, exit cleanly; the next session resumes from the queue.
6. **Server lifetime.** The model server is started **once** per session and never restarted between tasks — prefix caching dies with it.
7. **Failure honesty.** Any rollout with `status != ok` gets a line in `attempts.jsonl` and **one** retry; a second failure is final. A failed task is never silently dropped from the denominator.
8. **Freeze.** At the end of the arm block, write `armresults/packaging.csv` and the rollout card.

**Metrics logged** (per rollout §2.3; per arm aggregated): `resolved_rate` (Wilson CI), `paired_delta_vs_ctrl` + 10 k bootstrap CI, exact McNemar `fixed`/`broke`/`p`, `median_score` across the sweep, `out_of_enum_tool_calls` (target → 0), `schema_invalid_args`, `empty_patch_rate`, `no_patch_rate`, `tool_call_validity_rate`, `compaction_events`, `max_context_tokens_seen`, `T_out`, `T_in`, `wall_seconds`, `budget_utilisation` (`sum(t_i)/720 min`), `prefix_cache_hit_rate`, `evidence_tokens`, `gold_file_in_evidence`.

**Exit gate:** advance a packaging arm only if it gains **≥ 2 tasks-equivalent** on the paired synthetic set (Δ ≥ MDE) **and** does not raise `T_out` by more than 10%. Per §R2.5(1): if the packaging effect is ~0 on both the synthetic and the 129-task set, the paper thesis pivots to the allocation policy alone — record the null result and stop searching.

---

### NB6 — Budget-allocation experiments (the **A** problem; the identified research gap)

**Purpose.** The anytime, deadline-constrained stopping problem: the resolved-vs-`k` saturation curve, the two-phase broad→depth schedule, and — the novel quantity — the **displaced-task cost** of extra samples.

**Accelerator:** L4x4. **Runtime:** 1–2 sessions. Same driver as NB5 with `PHASE=allocation`.

**Key cells, in order**

1. **Reuse the NB5 control arm; do not re-run it.** This shared control is the single largest quota saving in the project.
2. **Arm matrix:** `alloc_seq_1` (= control); `alloc_2phase` (broad pass ≤ 180 s/task on all tasks, then a depth pass on the top quartile by promise score); `alloc_deadline` (hard per-task deadline + forced `submit_patch()` on expiry); `alloc_cap20` (hard 20-tool-call cap).
3. **Fixed-budget framing.** Every arm runs with the *same* total wall-clock allowance (720 min of task time), so arms are compared at equal cost. Record `tasks_attempted`, `tasks_completed`, `tasks_timed_out`, `sum(t_i)`.
4. **Selection sweep (Phase 4).** On a 60-task stratified subsample, sample `m ∈ {1,2,4,8}` candidates per task and rank by (i) `py_compile` survival, (ii) focused-pytest survival on the repo's own suite, (iii) a self-consistency vote across samples, (iv) a PAFT-style over-edit penalty (prefer smaller diffs). Record which ranker selected the submitted patch and whether it was correct.
5. **Saturation curve.** For each `m`: `resolved@m`, `tokens@m`, `wall@m`, `marginal_resolved_per_GPU_hour`. The **saturation point** is the paper's deliverable.
6. **Displaced-task cost.** From the measured `T_out` and `t_i`: `displaced_tasks(m) = n_tasks * (t_i(m) - t_i(1)) / 360`. No public paper reports this quantity.
7. **Stopping diagnostics.** Log `get_status()` at every turn boundary; fit the empirical relation between `budget_seconds_remaining` and whether additional work converted a failure into a pass. This is the reward-signal data for the paper's allocation section.

**Metrics logged:** `tasks_attempted`, `tasks_completed`, `tasks_timed_out`, `sum_t_i`, `budget_utilisation`, `resolved@m`, `marginal_resolved_per_GPU_hour`, `displaced_tasks(m)`, `saturation_m*`, `promise_score_auroc` (how well the depth-pass selector predicts success), `submit_before_expiry_rate`, `forced_submit_rate`.

**Exit gate:** all ~120 tasks attempted with `sum(t_i) ≤ 600 min` measured, i.e. a 20% margin under the 720 min cap. If not, `max_time_minutes` in NB9 is wrong.

---

### NB7 — LoRA SFT

**Purpose.** Train rank-≤16, partial-coverage adapters on the verified replay store. **Secondary track** — it must never become a dependency of Phases 0–4.

**Accelerator:** **TPU v5e-8 preferred** (separate free pool, preserving GPU quota for rollouts); L4x4 fallback. **Runtime:** TPU 1–3 × 720 min; L4x4 ≈ 14 wall-h (28 quota-h ≈ 1.2 sessions) per 2 k trajectories at 8 k tokens.

**Key cells, in order**

1. **Build the replay store from the ledger, not from a fresh rollout.** Per graded rollout keep `(prompt, responses, tool observations)` and attach the verdict. Drop test-patch files, trajectories with fewer than 3 tool calls, byte-identical duplicates; dedupe by `patch_sha256`.
2. **Masking.** SRFT/PAFT-style: mask the loss on turns flagged erroneous by the critic and on tool-error turns, but **keep those turns in context**. Emit `mask_rate` — a mask rate above ~35% means the critic is too aggressive.
3. **`BACKEND=tpu` path:** MaxText/Tunix LoRA SFT on `gemma-4-31B-it-qat-q4_0-unquantized` (**bf16**; v5e is bf16-only), then convert the Orbax checkpoint to a PEFT `adapter_config.json` + `adapter_model.safetensors`. **The conversion is the risk** — see the gate.
4. **`BACKEND=l4` path:** Unsloth packed-INT4 QLoRA (PR #11537) directly on the shipped checkpoint: **rank 8–16, partial layer coverage**, `target_modules` restricted to the projections the checkpoint actually quantises (q/k/v/o/gate/up/down), `attn_implementation="sdpa"` (FlashAttention rejects the global-layer `head_dim=512`), gradient checkpointing, gradient clipping 1.0 (reported ~11,000 grad-norm spikes), and **chunked cross-entropy** — the 262,144-token vocab makes dense logits 4.3 GB at seq 8192, the most commonly forgotten memory term for this checkpoint.
5. **Sequence length.** Train at **4,096–8,192 on compacted trajectories**, not 32 k. SERA's 32 k / 3-epoch setting is the anchor, but its cost is 40 GPU-days at full FT; the honest move here is compaction.
6. **Two adapters, not one** (ADK supports `adapter:` per agent): a **coder** adapter for patch emission and a **tools** adapter for read-only analysis. Keeps each responsibility low-rank and inside the §R2.2 boundary.
7. **Volume ladder.** Train at 1 k / 2 k / 5 k trajectories and measure the score-vs-volume curve before spending the rest — SERA's own data-efficiency claim says most of the value is early.
8. **Every checkpoint gets a canary** (NB8) before it is used for anything. No exceptions.

**Metrics logged:** `train_tokens`, `train_wall_h`, `gpu_hours`, `tokens_per_sec`, `loss` (per 50 steps), `grad_norm` (flag anything > 100), `mask_rate`, `epochs`, `traj_count`, `adapter_sha256`, `adapter_bytes`, `rank`, `alpha`, `target_modules`, `layer_coverage`, `peak_vram_gb`.

**Exit gate:** the adapter is **PEFT-loadable**, **rank ≤ 16**, **partial coverage**, and passes the NB8 canary. Otherwise it is not shipped — per §R2.2's explicit do-not list.

---

### NB8 — Adapter canary and determinism gate

**Purpose.** Resolve the single highest-risk unknown in the project: does a PEFT adapter actually change behaviour on the **shipped** int4 W4A16 compressed-tensors base, in the **scorer's** engine? Per [harness.md](../harness/harness.md) §6.3, no public scoring run had ever demonstrably shown an adapter changing a result.

**Accelerator:** L4x4. **Runtime:** 60–90 min (0.1 session), deliberately cheap because it runs once per candidate adapter.

**Key cells, in order**

1. Start the server with `--enable-lora --max-loras 8 --max-lora-rank 128` and `--lora-modules coder=<path> tools=<path>`, exactly as `VllmServer(adapter_manifest=...)` would.
2. **Registration test.** `discover_adapters()` + `create_model_registry(aliases=[declared, TARGET])` must resolve `openai/coder` and a completion must return 200.
3. **Logit-delta test.** Fixed prompt, `temperature=0`, adapter **off** vs **on**; compare the first 20 generated tokens and the top-5 logprobs at each of the first 10 positions. `adapter_changes_logits = (tokens differ) OR (max |logprob delta| > 0.05)`. **If false, the adapter is a no-op and must not ship.**
4. **Determinism test.** Same prompt, `temperature=0`, twice within the process and once **after a full server restart**; byte-identical required. This is an exact reproduction of the vLLM #50059 failure signature.
5. **Rank/coverage sweep.** Test `{r8 partial, r16 partial, r16 all-layer, r32 all-layer}` and record determinism per cell. **Expected: the all-layer cells fail.** The measured boundary is itself a paper contribution.
6. **Long-prompt test.** A 28 k-token prompt with LoRA enabled must return 200 within 120 s — the reported KV-collapse failure. Record `ok_28k_with_lora`.
7. **Parser test.** A native tool call must still parse through `tool_call_parser='gemma4'` with LoRA on.
8. **Verdict.** Write `armresults/canary_<adapter>.json` with `{register_ok, logit_delta, determinism_within, determinism_across_restart, rank, coverage, ok_28k_with_lora, parser_ok, VERDICT: PASS|FAIL}`.

**Metrics logged:** `logit_delta_max`, `token_diff_count`, `determinism_within`, `determinism_across_restart`, `rank`, `coverage`, `ok_28k_with_lora`, `ttft_ms_28k`, `kv_cache_tokens`, `verdict`.

**Exit gate:** `VERDICT == PASS` on **all** of register / logit-delta / within / across-restart / parser. Failing any one sends the adapter to the bin and the no-adapter bundle ships. Per §R2.5(3), if adapters stay non-deterministic on the scorer's stack the training track is declared dead in the paper — that is a publishable negative result, not a failure of the project.

---

### NB9 — Submission packaging and validation

**Purpose.** Mirror the organiser's validator offline, so a YAML error or a 3 GiB overrun is never discovered at the cost of a daily submission.

**Accelerator:** CPU. **Runtime:** 10–20 min.

**Key cells, in order**

1. **Assemble** a staging dir: `agent.yaml` at the **root** (not nested), `eval_config.yaml`, `configs/sampling.yaml`, `prompts/system.md`, `sub_agents/*.yaml`, `skills/<name>/SKILL.md` (with `references/`, `assets/`, `scripts/` — **never `resources/`**, ADK rejects it), and `adapters/<name>/` only if NB8 passed.
2. **`compile_submission()` locally.** It must construct the full `LlmAgent` tree with no exception. This is the cheapest gate and it catches every YAML mistake.
3. **Zip-layout assertions.** `agent.yaml` at the root; no `../` and no symlink escapes (`realpath` + `commonpath` per entry); every non-directory suffix in `ALLOWED_SUBMISSION_EXTENSIONS` (assume `.yaml/.yml/.md/.json/.safetensors/.txt` only — the exact set is unpublished, so nothing else may appear); no `.py` outside `skills/*/scripts/`.
4. **Size gate.** Sum **uncompressed** `info.file_size` and assert **< 3 GiB** (not 20 GB — [harness.md](../harness/harness.md) §0.2).
5. **Tool-enum gate.** Regex every tool-name string in every YAML, prompt and skill; assert membership in the 9-tool enum `{run_command, submit_patch, get_status, read_file, edit_file, write_file, get_code_neighbors, search_similar_code, get_code_subgraph}`. An undeclared tool name ends the task **and discards the patch**.
6. **Budget arithmetic** (written to `submission/budget_check.json`):

~~~
N_expected         = 120
max_time_minutes   = 5.5      # 5.5 * 120 = 660 min < 720, an 8% margin
max_tool_calls     = 20       # explicit; never rely on the default
max_turns          = 18       # EXPLICIT; omitting it -> no turn budget + a 500-call fallback
timeout_seconds    = 60       # per shell command
worst_case_seconds = N_expected * max_time_minutes * 60
assert worst_case_seconds <= 0.92 * 43200
~~~

   Also assert `thinking_budget: 0` is **not** set on the vLLM path — that value is the `transformers`-backend workaround, and the backend rejects `chat_template_kwargs`/`thinking_token_budget` with a misleading 422.
7. **Adapter gate.** If `adapters/` is non-empty: assert `canary_<name>.json` has `VERDICT: PASS` **and** the shipped `.safetensors` sha256 equals the canary's. If no canary exists, **strip the adapter** and ship the no-adapter bundle.
8. **Bundle smoke run** on ≥ 10 tasks (including one that previously errored) through the NB2 grader, using the bundle's *own* config with the `eval_config.yaml` budgets. Record `bundle_smoke_resolved` and `bundle_smoke_errors`.
9. **Emit** `submission.zip` via `shutil.make_archive(base, 'zip', root_dir=AGENT_DIR)` (nothing nested), plus `submission/validation.json`, `submission/budget_check.json`, `submission/bundle_sha256`.
10. **Record the submission** in `attempts.jsonl` with `{submission_id, bundle_sha256, eval_config, wheel_fp, server_fp, date, expected_effect_size, decision_rule}`. A submission without a pre-registered decision rule is not allowed.

**Metrics logged:** `entries`, `uncompressed_bytes`, `max_entry_bytes`, `extensions_seen`, `compile_ok`, `tool_enum_violations`, `worst_case_seconds`, `budget_margin_pct`, `adapter_included`, `canary_verdict`, `bundle_sha256`.

**Exit gate:** `compile_ok == true` **and** `tool_enum_violations == 0` **and** `worst_case_seconds <= 0.92*43200` **and** (no adapter **or** canary PASS). Only then proceed to §8.

---

### NB10 — Analysis, run ledger and resume driver

**Purpose.** Turn the ledger into decisions: the next session's work queue, the rollout cards, the paired statistics, the winner's-curse adjustment, and the weekly re-budget.

**Accelerator:** CPU. **Runtime:** 20–40 min.

**Key cells, in order**

1. **Load** `runs.jsonl`, `attempts.jsonl`, `state.json` and every `armresults/*.csv`. Assert referential integrity: every `runs.jsonl` key has an `attempts.jsonl` line, and every `rollout_key` recomputes from its own fields.
2. **Rollout card per arm** (§2.4), with failed, errored and skipped runs in the denominator and the error classes stated.
3. **Statistics.**
   * Wilson 95% CI for every rate — never `p ± 1.96 se`, never the CLT at this n.
   * Paired bootstrap (10,000 resamples over tasks) of `d_i = r_i^B − r_i^A`, where `r_i` is the per-task mean over `k`. Report delta, `[lo, hi]`, paired-t p, Wilcoxon p.
   * Exact McNemar on the binary collapse (resolved-at-least-once), reporting `fixed`, `broke`, `n_d`, `p`.
   * `n_eff` = tasks with ≥ 1 pass and ≥ 1 fail across arms. Report it beside `n`; on SWE-bench-Verified the top-10 `n_eff/n` was 0.33, and ours should be expected to be similar.
   * **Holm correction** across the arm family.
   * **Winner's curse:** report the **median** arm score for sweeps, plus the selection-adjusted estimate from a 5-fold split **by repo and by issue age**.
4. **Re-budget cell.** Read the measured `rho`, `T_out`, `OV`; recompute `R`, the per-arm quota cost, and the MDE table; emit `armresults/weekly_plan.md` with what fits in the next 1.25 sessions and what is cut. **This cell runs every week; the plan is re-derived, never remembered.**
5. **Queue builder.** Generate `ckpt/queue.jsonl` for the next phase, dedupe against `runs.jsonl`, write `state.json`.
6. **Resume recipe.** Print exactly: which notebook runs next, which dataset versions to attach, the `queue_hash`, expected rollouts, expected quota-hours.
7. **Flush.** Emit the new `gamma4-runledger` version content (Tier F performs the upload).

**Metrics logged:** everything in §2.4, plus `rho_measured`, `T_out_measured`, `OV_measured`, `R_measured`, `sessions_needed_next_week`, `quota_h_next_week`, `arms_over_MDE`, `arms_over_subscription_pct`.

---

## 5. Session and resume strategy for the 720-minute cap

### 5.1 The shape of a session

Every L4x4 notebook is a **single bounded work-stealing loop**, not a script. Budget it explicitly:

| Phase | Minutes | Notes |
|---|---|---|
| attach datasets + assert fingerprints | 3–8 | fail fast, before any GPU time is spent |
| restore compile caches | 2–4 | skips graph capture; saves more than it costs |
| sandbox image load | 3–5 | `docker load` of a 387 MB tar |
| wheel install + sp-cache restore | 3–6 | the 37-package headless path |
| model server start | 6–12 | 23.3 GB from the Kaggle Model cache into VRAM |
| **work loop** | **≤ 600** | the only productive time; hard break at `DEADLINE` |
| flush + ledger write + cache export + save | 15–25 | **never skipped** — this is the resume material |
| **total** | **≤ 700** | 20 min of slack under the 720 cap |

~~~python
T0       = time.monotonic()
DEADLINE = T0 + 600*60     # the work loop stops here
HARD_STOP= T0 + 690*60     # flushing must have started by here
~~~

The loop's single guard:

~~~python
est = 1.35 * ewma(rollout_seconds, last=20)   # a safety factor, not a hope
if time.monotonic() + est > DEADLINE: break
~~~

### 5.2 What must be persisted, and where

All durable state goes to `/kaggle/working/`, because that directory becomes the notebook version's **output**, and a notebook output is attachable as an input to the next notebook (*Add Data → Your Work → Notebook Output*). Two mechanisms, in order of preference:

| Mechanism | When | How |
|---|---|---|
| **Notebook-output chain** (offline-safe, default) | every session | write to `/kaggle/working/ckpt/`; the next session attaches the previous version's output |
| **Tier-F dataset flush** (canonical) | after each session | an internet-enabled CPU notebook reads the output, appends it to the append-only `gamma4/runledger` dataset, and versions it; the next session attaches that pinned version |

Use **both**. The output chain works with no internet and no manual step; the dataset version is the durable, addressable, diffable copy that survives a notebook deletion.

**Persist exactly this — nothing else:**

1. `ckpt/state.json` — `{phase, queue_hash, completed_count, last_rollout_key, next_session_hint}`.
2. `ckpt/queue.jsonl` — immutable once written; the resume logic needs it byte-stable.
3. `ckpt/runs.jsonl` + `ckpt/attempts.jsonl` — append-only, `fsync` after every line.
4. `ckpt/trajectories/*.jsonl` + `ckpt/patches/*.diff` — the replay store, which feeds NB7 for free.
5. `ckpt/cache/graders/*.json` — verification is deterministic; never re-run it.
6. `profiles/*.json` — the fingerprints.
7. `armresults/*` after analysis.

**Explicitly not persisted:** the server's KV cache; the `sp_base.tar` (already a dataset); sandbox container state (never reused across tasks); anything under `/kaggle/temp`.

### 5.3 Idempotency rules (the four that make resume safe)

1. **Deterministic keys.** `rollout_key` is a pure function of the treatment vector plus the seed (§2.2). No timestamps, no UUIDs, no counters in the key.
2. **Ledger-first skip.** The loop builds the completed-key set from `runs.jsonl` and processes only uncompleted queue entries. It never trusts `state.json` alone: a crashed session can leave the cursor stale, so the cursor is *derived* from the ledger on every start.
3. **Atomic writes.** Every record goes to `<file>.tmp`, then `flush()`, `os.fsync()`, `os.replace()`. A crash loses at most the in-flight rollout.
4. **Partial rollouts are discarded, not resumed.** The server's KV state dies with the session, so a half-finished rollout is un-replayable. Its key stays uncompleted and it is re-run from scratch. This is deliberate, and it keeps the run count honest.

### 5.4 Cross-session costs and how to avoid them

| Cost | Cold | Warm resume | Mitigation |
|---|---|---|---|
| model load | 6–12 min | same | unavoidable; amortise by never restarting the server mid-session |
| CUDA graph capture / torch.compile | 4–8 min | ~0 | persist `/root/.cache/vllm`, `/root/.cache/torch`, the triton cache in `gamma4-vllm-cache`; NB1 writes it, every session restores it |
| sp cache rebuild | 5–15 min | ~0 | ship `sp_base.tar` in `gamma4-sp-cache`; restore instead of build |
| sandbox image build | 10–20 min | ~0 | ship the tar; `docker load` only |
| wheel resolution | 3–8 min | ~0 | ship the pinned wheelhouse; install with `--no-index --find-links` |

**Net: a well-prepped session has ~10 min of unavoidable overhead and ~600 min of work. A careless one loses 40 min per session, which is 6.6% of the entire weekly quota.**

### 5.5 Handling the two failure modes the cap creates

* **Timeout at 720 min.** The loop must break at 600 and finish flushing by 690. A notebook that reaches 720 without flushing loses the session's work. The guard lives in the loop, not in a human's head.
* **Interactive session death.** Prefer **Save & Run All (Commit)** for every long notebook: it gets the full 720 min, does not depend on a browser connection, and produces the saved output that is the resume material. Interactive runs are for cell development only.

---

## 6. Quota arithmetic

### 6.1 The unit and the probe

`1 quota-hour = 1 T4x2-equivalent GPU-hour`; `1 L4x4 wall-hour = 2 quota-hours`; `30 quota-h/week`. Verify with the NB0b calibration probe (§1.1) before trusting the schedule below. **If the measured multiplier is `x`, replace every `2` in this section with `x`.**

### 6.2 The formulas

~~~
W        = 630 min = 37,800 s                 usable work per session (720 - 90 overhead+flush)
R        = rho * W / T_out                    rollouts per session
E_arm    = x * n * k * T_out / (rho * 3600)   quota-hours for one arm
W_arm    = E_arm / x                          L4x4 wall-hours for one arm
S_arm    = W_arm / 10.5                       sessions for one arm
MDE      = sqrt(3.9245 / (k*n)) * 100         percentage points, 80% power, paired t
P        = x*30/2/10.5 = 1.25                 sessions per week (at x = 2)
~~~

### 6.3 Rollouts per session (`R`), at `W = 37,800 s`

| `T_out` \ `rho` | 60 tok/s | **120 tok/s** | 240 tok/s |
|---|---|---|---|
| 4,000 (synthetic) | 567 | **1,134** | 2,268 |
| 8,000 (target) | 283 | **567** | 1,134 |
| 12,000 (baseline) | 189 | **378** | 756 |
| 16,000 | 142 | **283** | 567 |

### 6.4 The cost of every core design, at `rho = 120 tok/s`

| Design | rollouts | output tokens | L4x4 wall-h | sessions | quota-h | **MDE (pp)** |
|---|---|---|---|---|---|---|
| 129 × k=1 @ 12 k | 129 | 1.55 M | 3.6 | 0.34 | 7.2 | 17.4 |
| 129 × k=1 @ 8 k | 129 | 1.03 M | 2.4 | 0.23 | 4.8 | 17.4 |
| 129 × k=2 @ 8 k | 258 | 2.06 M | 4.8 | 0.46 | 9.6 | 12.3 |
| **129 × k=4 @ 8 k** | 516 | 4.13 M | 9.6 | 0.91 | 19.1 | **8.7** |
| **129 × k=8 @ 8 k** | 1,032 | 8.26 M | 19.1 | 1.82 | 38.2 | **6.2** |
| 129 × k=16 @ 8 k | 2,064 | 16.5 M | 38.2 | 3.64 | 76.5 | 4.4 |
| **1000 × k=1 @ 4 k** | 1,000 | 4.0 M | 9.3 | 0.88 | 18.5 | **6.3** |
| **1000 × k=2 @ 4 k** | 2,000 | 8.0 M | 18.5 | 1.76 | 37.0 | **4.4** |
| 1000 × k=4 @ 4 k | 4,000 | 16.0 M | 37.0 | 3.53 | 74.1 | 3.1 |

**Read the table twice.** `129×k=8` and `1000×k=2` cost almost exactly the same (1.82 vs 1.76 sessions) but the synthetic design has a **30% smaller MDE** (4.4 vs 6.2 pp). The synthetic set wins **only because synthetic tasks are shorter**: at equal `T_out`, power per token is identical, since `MDE² · tokens` is constant.

> **Synthetic tasks buy external validity and freedom from tuning contamination; their shorter trajectories are what buy power.** Both must be measured, not assumed. If `T_out_synth` measures 4 k while `T_out_real` measures 12 k (the baseline), synthetic screening is ~3× more efficient per GPU-hour, and the design below is the right one.

### 6.5 The statistical design: paired × repeated × graded

**The unit of analysis** is the per-task rate `r_i = (1/k) Σ_j Y_ij`. Pairing cancels task difficulty; repetition cancels run noise; grading — a rate rather than a bit — is what makes `k` worth paying for.

| Tier | Set | n | k | rollouts | sessions | MDE | Role |
|---|---|---|---|---|---|---|---|
| **S1 screening** | synthetic | 1,000 | 1 | 1,000 | 0.88 | 6.3 pp | cheap rejection of large effects; prompt and hyperparameter sweeps |
| **S2 screening (stratified)** | synthetic | 300 | 1 | 300 | 0.26 | 11.4 pp | smoke-test a new arm before spending a session |
| **S3 confirmatory (primary)** | synthetic | 1,000 | 2 | 2,000 | 1.76 | **4.4 pp** | the pre-registered headline comparison |
| **S4 confirmatory (ecological)** | real usable | ≤129 | 4 | ≤516 | 0.91 | **8.7 pp** | the real-task claim; guards against synthetic-set artefacts |
| **S5 confirmatory (deep)** | real usable | ≤129 | 8 | ≤1,032 | 1.82 | 6.2 pp | only if S3 and S4 disagree and quota remains |
| **S6 end-to-end** | public LB | 58 | 1 per run | 0 GPU | 0 | aggregate only | crash/timeout/score sanity; ≤ 2 tasks of resolution |

**Analysis rules (pre-registered, from §R2.3 and [lit_failures_benchmarks.md](../literature/lit_failures_benchmarks.md) §8):** Wilson CIs; paired bootstrap over tasks (10 k); exact McNemar on the binary collapse; `n_eff` reported beside `n`; Holm across the arm family; **median, not max**, for any sweep; 5-fold held-out splits **by repo and by issue age**; adopt an arm only if it clears its tier's MDE **and** does not regress `T_out` by more than 10%.

**The winner's curse, priced.** At `n=129, p≈0.2`, trying `M` configurations inflates the best observed score by `z_{1−1/M}·sqrt(p(1−p)/n)` ≈ **+3.0 pp (M=5), +5.8 pp (M=20), +8.2 pp (M=100)**. Our arm families are M ≈ 4–10, so budget a **+3–4 pp optimism correction** and report the held-out-fold estimate as the headline.

> **An important correction about the scored channel.** The scored run returns an **aggregate integer 0–58 only** — there is no per-task feedback. It therefore **cannot** be used as a high-power paired McNemar source, and it cannot resolve a 6 pp difference. Reserve scored submissions for (a) proving the bundle runs at all, (b) large-effect (≥ 6 tasks = +10 pp) confirmations, and (c) the two final selections. Do not spend scored days on small A/B questions; spend GPU sessions, which do give per-task verdicts.

### 6.6 The 6-week plan to the paper deadline, and the triage it forces

**Capacity to 12 Nov 2026:** 4.43 weeks × 1.25 sessions = **5.5 L4x4 sessions** = 55 usable GPU-hours ≈ **2,980 rollouts at 8 k** ≈ **5,950 at 4 k**.

| Unit | What | Rollouts | Sessions | Cumulative |
|---|---|---|---|---|
| U0 | NB0 data repair + NB0b quota probe (CPU) | 0 | 0.00 | 0.00 |
| U1 | NB1 bring-up + `rho`/`OV`/`T_out` calibration; NB2 gold control (CPU) | ~5 | **0.15** | 0.15 |
| U2 | NB3 synthetic dev set (CPU, docker) | 0 | 0.00 | 0.15 |
| U3 | NB4 localisation benchmark (CPU + 0.05 session for the expansion arm) | ~0 | **0.05** | 0.20 |
| U4 | **Phase 1a format discipline**: 129 real × k=1 × {ctrl, enum, oneturn, all} @ 8 k | 516 | **0.91** | 1.11 |
| U5 | **Phase 1b evidence packaging**: 500 synthetic × k=1 × {pkg_ctrl, pkg_bookend, pkg_combined} @ 4 k | 1,500 | **1.32** | 2.43 |
| U6 | **Phase 3 allocation**: 129 real × k=1 × {2phase, deadline, cap20} @ 6 k (control shared from U4) | 387 | **0.68** | 3.11 |
| U7 | **Phase 4 selection**: 60 real × {m=2, m=4} @ 12 k + ranker comparison | 360 | **1.19** | 4.30 |
| U8 | **NB7 SFT** on **TPU v5e-8** (separate pool, 0 GPU quota) + NB8 canary on L4x4 | ~20 | **0.30** | 4.60 |
| U9 | **S3 confirmatory**: 1,000 synthetic × k=2 for the surviving treatment @ 4 k | 2,000 | **1.76** | 6.36 |
| U10 | Reserve / re-runs / wheel-set churn | — | **0.30** | 6.66 |

**U9 does not fit.** 6.66 sessions against 5.5 available. **Triage, in the order things get cut:**

1. **Move NB7 entirely to TPU v5e-8** (already assumed). If the TPU draws on the same pool, cut SFT to a single 1 k-trajectory pilot or drop it to a paper negative result.
2. **Cut U7 to `m ∈ {1, 4}` on 60 tasks** (saves 0.6 session); the saturation curve survives coarsely.
3. **Cut U5 to two arms (ctrl + combined) on 500 tasks** (saves 0.44 session).
4. **Cut U9 to 1,000 synthetic × k=1** (saves 0.88 session; MDE degrades 4.4 → 6.3 pp).
5. **Never cut U4.** Format discipline has the largest expected effect per GPU-hour in §R2.2 (rank 1) and costs one session.

**Post-paper (Days 32–51, +2.9 weeks = 3.6 sessions)** is where S4 (`129×k=4`, 0.91 session, 8.7 pp), S5 (`129×k=8`, 1.82 sessions, 6.2 pp) and the two final scored submissions live.

---

## 7. Caching plan

Every cache below is keyed by an explicit fingerprint and is **never** invalidated by guesswork. A changed fingerprint invalidates exactly the entries derived from it.

| # | Cache | Key | Store | Invalidation rule |
|---|---|---|---|---|
| 1 | **wheel cache** `/tmp/swegemma_sp_cache_v8/` | *none* — keyed by filename only (trap 1) | `gamma4-sp-cache`, stamped with `wheel_fp` | **delete the directory whenever `wheel_fp` changes.** Compare the stamp at session start; on mismatch `rm -rf` and restore from a matching dataset version, else rebuild |
| 2 | **vLLM prefix cache** | prefix content | in-process; dies with the server | **never restart the server mid-session.** Order every prompt as `[invariant prefix][per-task tail]`; the invariant prefix = system prompt + skill catalogue + repo map |
| 2a | repo-map prefixes | `sha256(repo map)` | only **4** of them (129 tasks → 4 repos) | recompute only when `graph_fp` changes |
| 2b | ADK `ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10)` | — | may be a **no-op** on the LiteLLM/vLLM path | do not rely on it; the measured levers are 2 and 2a, verified by `vllm:prefix_cache_hit_rate` in NB1 |
| 3 | **repaired graph / embeddings** | `graph_fp` | `gamma4-graphs-repaired` v1 | recompute only if the raw data version changes; the repair is a one-time artefact |
| 4 | **compiled artefacts** | `(vllm_ver, torch_ver, driver, model_sha)` | `gamma4-vllm-cache` — `/root/.cache/{vllm,torch,triton}` | never regenerate on a warm session; regenerate only on a stack change |
| 5 | **sandbox image** | docker digest | `gamma4-sandbox-image` (tar) | regenerate only on a Dockerfile change |
| 6 | **sandbox base tarball** | `wheel_fp` | `gamma4-sp-cache` | same rule as 1 |
| 7 | **re-embeddings** | `sha256(repo@commit + encoder_sha)` → `ckpt/cache/emb/<key>.npz` | ledger | encoder change only |
| 8 | **retrieval results** | `sha256(task_id + retrieval_config_hash + graph_fp)` | `ckpt/cache/retrieval/` | config or graph change |
| 9 | **grader verdicts** | `sha256(task_id + patch_sha256 + sandbox_fp + wheel_fp)` | `ckpt/cache/graders/` | **verification is deterministic — never re-run the same key.** This is the largest CPU saving in the project |
| 10 | **rollout records / replay store** | `rollout_key` | `ckpt/runs.jsonl`, `ckpt/trajectories/` | never invalidated; a changed `server_fp` creates *new* keys instead of overwriting |
| 11 | **tokenizer / chat template** | model revision | `gamma4-vllm-cache` | model revision change only |
| 12 | **arm results / analysis** | `(runs.jsonl sha, analysis code commit)` | `armresults/` | analysis code change only; cheap to recompute |

**Rules that make the caching safe:** (a) every cache directory has a `_fp` stamp file beside it; (b) a session may not use a cache whose stamp it has not read; (c) a *mismatch* is an abort, not a warning; (d) cache hits are counted and reported in the run ledger, so a session that silently rebuilt everything is visible in the metrics.

---

## 8. Pre-flight checklist before every scored submission

Run in order. Any FAIL is a hard stop. All of it is automated in NB9; this is the human-readable mirror.

**A. Provenance (5 checks)**

1. `wheel_fp` equals the `wheel_fp` of the session in which the winning arm was measured. If the wheelhouse moved, **re-run the canary and the gold control first**.
2. The `/tmp/swegemma_sp_cache_v8/` stamp equals `wheel_fp`.
3. `graph_fp` equals the measured one, and all 256 graph plus 256 embedding files are >100 bytes.
4. `tasks_fp` equals the measured one.
5. The bundle's `eval_config.yaml` serving assumptions match `server_fp` (`max_model_len=32768`, TP=4, `gemma4` parsers).

**B. Bundle integrity (6 checks)**

6. `compile_submission()` returns without exception.
7. `agent.yaml` at the archive root; no `../`; no symlink escapes.
8. Every extension is in the allow-list; no `.py` outside `skills/*/scripts/`; nothing under `resources/`.
9. Uncompressed total < 3 GiB.
10. Every tool name in every prompt and YAML is in the 9-tool enum.
11. `bundle_sha256` recorded in `attempts.jsonl` with a pre-registered decision rule.

**C. Budget (5 checks)**

12. `max_time_minutes × N_expected ≤ 0.92 × 720 min` — at N=120 this forces `max_time_minutes ≤ 5.5`.
13. `max_tool_calls` explicit and ≤ 20.
14. `max_turns` **explicitly set** — omitting it means no turn budget plus the internal 500-call fallback.
15. `timeout_seconds` set (60 recommended); per-command timeouts sit inside the 12 h global budget.
16. `thinking_budget` is not 0 on the vLLM path (that is the `transformers`-backend workaround, not the primary path).

**D. Adapter (3 checks — skip if no adapter)**

17. `canary_<name>.json` has `VERDICT: PASS` on all five sub-tests.
18. The shipped `.safetensors` sha256 equals the canary's.
19. A no-adapter fallback bundle exists, built and validated, ready to swap in.

**E. Behavioural (4 checks)**

20. The bundle smoke run on ≥ 10 tasks **including one that previously errored** completes with `bundle_smoke_errors == 0`.
21. No skill script is the agent's first action (trap 8).
22. All ~120 tasks are attemptable within budget — confirmed by NB6's `sum(t_i) ≤ 600 min` measurement.
23. Only one submission is pending, and the expected 22–46 h scored turnaround sits inside the deadline.

**F. Bookkeeping (2 checks)**

24. The submission is logged with `{submission_id, date, bundle_sha256, eval_config, expected_effect_size, decision_rule, fallback}`.
25. The result is written back to `attempts.jsonl` within 48 h, **including the score**, so the ledger is complete for the paper's rollout card.

---

## 9. Risk register: what would falsify the plan, and the check that catches it

| Trigger | Where measured | Action |
|---|---|---|
| `rho` measures < 60 tok/s | NB1 | halve the arm matrix; cut U5 and U7 to single arms; the synthetic set becomes mandatory, not optional |
| TPU draws on the same quota pool | NB0b | NB7 is cut to a 1 k-trajectory pilot or dropped; the paper reports the adapter track as unrun |
| Gold control does not reproduce ~43/129 | NB2 | **stop** — the sandbox, wheel set or data are wrong and every downstream number is void |
| Usable list is not stable across two runs | NB2 | **stop** — the ceiling is not a constant and no resolve rate can be interpreted |
| Packaging effect ≈ 0 on both synthetic and real | NB5 | §R2.5(1): pivot the paper thesis to the allocation policy; report the null prominently |
| Localisation gate already ≥ 90% with plain grep+BM25 | NB4 | §R2.5(2): drop Phase 2 entirely; the negative result on the shipped embeddings stands |
| Adapter non-deterministic across restarts | NB8 | §R2.5(3): ship the no-adapter bundle; the training track becomes a paper negative result |
| `sum(t_i)` exceeds 600 min at N=120 | NB6 | reduce `max_time_minutes` and re-validate; an overrun historically **errors the entire submission** |
| `out_of_enum_tool_calls` does not fall to ~0 | NB5 | the format-discipline lever failed; the paper's rank-1 intervention is falsified — report it |
| Two scored runs of a byte-identical bundle differ by ≥ 2 tasks | scored channel | that is the measurement floor; stop attributing anything below 2 tasks to the treatment |

---

## 10. What this spec deliberately does not do

* It does not re-derive the research questions — those stay in [Computational-Goal-and-Plan.md](Computational-Goal-and-Plan.md) and its Revision 2 block.
* It does not assume compute is free. The brief says compute is not a constraint; **quota is**, and §6 is the arithmetic that proves it.
* It does not promise the 6-week plan fits. §6.6 shows it does **not** (6.66 sessions against 5.5) and gives an explicit triage order. A plan that claims to fit is a plan that has not been costed.
* It does not resolve the four unknowns in [harness.md](../harness/harness.md) §7 (`ALLOWED_SUBMISSION_EXTENSIONS`, the `AgentTool` spelling, `adk-eval-core`'s API, the scored compaction values). NB9 asserts and aborts on the first two rather than guessing; NB1 and NB2 empirically pin whatever the pinned wheel set actually does.

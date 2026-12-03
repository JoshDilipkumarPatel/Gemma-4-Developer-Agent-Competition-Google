# Findings from notebook (11) and the shared `submission.zip`

Read 13 Oct 2026. These are the strongest signals in the corpus so far — several change what to do next.

---

## 1. The shared `submission.zip` has two defects

2,569 bytes, 6 entries, adapter-free: `agent.yaml`, `configs/sampling.yaml`, `eval_config.yaml`, `prompts/system.md`, `prompts/analyzer.md`, `sub_agents/code_analyzer.yaml`.

| # | Defect | Consequence |
|---|---|---|
| 1 | **`thinking_level: medium` present** in `configs/sampling.yaml` | The harness README says to omit it when serving through vLLM's OpenAI endpoint — it maps to OpenAI's `reasoning_effort` and breaks the Gemma path |
| 2 | **`max_time_minutes: 8`** with `max_tool_calls: 20`, `max_turns: 30` | **8 min x ~120 tasks = 16 h against a 12 h hard cap.** If tasks run long the whole submission errors. The later 4.5-min budget is the correct value |

This bundle predates `2dfe9e2` (the 4.5-min budget commit). If the 13,205-byte validated artifact is what ships, this is a museum piece — but worth confirming, because a mis-declared budget is a silent whole-run failure.

## 2. The panel never submitted — or edited — on any task

Cell 74, twenty tasks:

~~~
task             steps  edit  submit
fastapi_14349       20     0       0
fastapi_14356       26     0       0
...                 ...    ...     ...
~~~

**Zero `edit_file` calls and zero `submit_patch` calls across all twenty tasks**, with 13-41 steps burned per task. Against a 4.5-minute budget, that is an agent that explores until the clock runs out.

This is consistent with your `exit=-1, patch_chars=0` failure mode, and it means the "2/20 resolved" number came from the harness's **automatic patch recovery** at teardown (the README documents it: on finish, nudge limit, call/turn exhaustion or timeout, the harness captures `git diff` itself), not from a deliberate submit.

**Implication:** the panel is measuring an agent that never reaches the Edit or Submit stages. That is a stronger statement than "localisation is weak".

## 3. The skill returned nothing on all 20 tasks — again

Cell 63/64:

~~~
stdout chars: 0 | contains candidates: False
~~~

on every task, with stderr showing:

~~~
Error processing line 1 of /usr/local/lib/python3.13/dist-packages/nvidia_cutlass_dsl_packages.pth:
  ModuleNotFoundError: No module named 'nvidia_cutlass_dsl'
Remainder of file ignored
Traceback (most recent call last):
  File "/tmp/swegemma_sandbox_.../workspace/.adk_exec_b4c7cfff.py", line 21, in _materialize_and_run
    runpy.run_path('scripts/locate.py', run_name='__main__')
~~~

So the 86% retriever was **still not in the loop** for this panel. The traceback is cut off before the exception line — I cannot tell whether this is the old `SyntaxError` or a new failure. **The full stderr after `runpy.run_path` is the single most useful thing you can send.**

## 4. The `.pth` hook is recreated by the installs — and the organiser's fix runs too early

That `nvidia_cutlass_dsl_packages.pth` traceback appears on **every** Python start inside the sandbox, including the agent's own `run_command` output.

The organiser's notebook deletes `*cutlass*.pth` — but it does so **before** installing, and installing `nvidia_cutlass_dsl` recreates the hook. **The cleanup must run last.**

Fixed in my canary: the deletion now happens **after** the torch/cutlass install, followed by a probe that runs a bare interpreter and prints stderr, so a dirty environment is caught immediately:

~~~python
for _pat in ("/usr/local/lib/python*/dist-packages/*cutlass*.pth",
             "/usr/local/lib/python*/site-packages/*cutlass*.pth"):
    ...
_probe = subprocess.run([sys.executable, "-c", "import sys; print('clean start')"],
                        capture_output=True, text=True)
if _probe.stderr.strip(): print("STILL DIRTY", _probe.stderr[:600])
~~~

Worth doing in your pipeline too: it removes a permanent traceback from every tool observation the agent sees.

## 5. Train/serve base mismatch — confirmed

Cell 70/71 load and train on:

~~~
/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/1
~~~

while the scorer serves `.../other/gemma-4-31b-it-qat-w4a16-ct/2`. `trainable%: 0.0127`, 3.98M trainable parameters.

So the adapter is trained against the **BF16** sibling and evaluated against the **int4 compressed-tensors** checkpoint. That is a genuine confound on top of the possibility that vLLM's LoRA-on-compressed-tensors path is simply broken (vLLM #50059). The two are separable with the vLLM canary.

## 6. Your wheel filter is better than mine was

Your install: **32 wheels installed, 9 skipped**, and the 9 skipped are exactly the cp312 builds that your cp313 dataset replaces. My first filter skipped **14** — it was wrongly dropping `llguidance-cp39-abi3` and `openai_harmony-cp38-abi3`, which are stable-ABI and perfectly installable. Yours is correct; mine is now fixed to match, using the `abi3` rule.

## 7. What the panel *does* confirm

- **The declared budget is enforced**: "4.5 minutes, 30 calls, 60 turns" appears in the run.
- **Cell 72 ran** the prompt-only selector over the 107 usable tasks (progress visible in the output) — that is a real, reusable measurement.
- **Cell 71**: base 11/20 with no adapter, identical to the adapter run.

---

## 8. What I would do next, ranked

1. **Send the full stderr of the skill failure.** Everything else is downstream of the skill actually returning candidates; the panel cannot improve while it returns nothing.
2. **Move the `.pth` cleanup to last** and re-probe a clean interpreter.
3. **Find out why the agent never edits.** 0 edits / 0 submits in 20 tasks is a stage-machine problem, not a quality problem. Look at where the steps go between turn 1 and turn 26.
4. **Confirm which zip ships**, and that its budget is not `8 min x 120`.
5. **Two-file edit** (your +9 estimate) and the **retrieval union** remain the two largest ceiling levers, but neither can be measured until the panel exercises Edit and Submit.

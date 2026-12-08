# Building a 31B SWE Agent From Scratch — Our Engineering Journey, the Flaws We Hit, and How We Fixed Them

**Competition**: [Google — The Gemma 4 Developer Agent Competition](https://www.kaggle.com/competitions/gemma-4-developer-agent) (`gemma-4-developer-agent`)  
**Kaggle Paper Track Writeup**: [Paper Track Submission](https://kaggle.com/competitions/gemma-4-developer-agent-paper/writeups/new-writeup-1794504315123)  
**Runtime**: `gemma-4-31b-it-qat-w4a16-ct` on 4× NVIDIA L4 (offline vLLM, `--tool-call-parser gemma4`, `--reasoning-parser gemma4`)  
**Final Architecture**: `G41` (`b2_d3g6_critic_lora_6m`) — 3-stage `SequentialAgent` with edit-isolated LoRA  
*(Final private leaderboard results will be added once Kaggle finalizes evaluation.)*

![Local screen vs Leaderboard divergence](assets/card.png)

Most competition writeups read like a neat, straight line from idea to final score. Real engineering never looks like that—and ours certainly didn't.

This writeup isn't about chasing a single leaderboard number. It's the story of **how we built this entire SWE agent system end-to-end**: every layer we engineered, the silent flaws we ran into along the way, how we diagnosed them, and the architectural decisions that finally made everything click together.

---

## 1. Where We Started — And Why Our Own Tools Fooled Us First

When you're iterating on an autonomous coding agent under strict Kaggle constraints (offline 4× L4 GPUs, tight per-task time and tool-call budgets, one submission per day), your **local evaluation harness** is your steering wheel.

Early on, our steering wheel was wired backwards. Changes that looked better locally behaved worse on Kaggle. Before touching model weights or fancy agent topologies, we stopped and audited our own measurement stack—and found **four silent flaws** hiding in plain sight:

![Four instrument defects](assets/fig1-four-defects.png)

1. **Our local environment didn't match the grader (`52/129` vs. `127/129`)**: Running all 129 *known-good gold patches* through our local setup only passed **52/129** tasks compared to **127/129** in the official `python:3.13-slim` container. Missing `imp`/`telnetlib` shims and non-editable package installs were disguising environment errors as "agent failures."
2. **Line-offset diff checking threw away valid fixes (`5/10 → 7/10`)**: Our local diff checker compared `{file: line_numbers}` instead of actual patch content. Whenever the agent produced a byte-identical fix shifted by a few lines, our script marked it wrong—hiding real wins for dozens of runs until content-level diff checking lifted local classification from `5/10` to `7/10`.
3. **The ADK harness was polluting our own retriever (`0.518` vs. `0.383`)**: The runner dropped temporary `.adk_exec_*.py` wrapper scripts right into the repo root containing the issue prompt in `sys.argv`. Naturally, our lexical search ranked `.adk_exec_*.py` `#1` (`0.518`) above the real source file (`0.383`).
4. **A two-byte bug silently killed retrieval for 20 runs**: An embedded 16 KB `locate.py` script had a single unescaped backslash (`SyntaxError` on line 74). Instead of crashing loudly, the agent quietly fell back to `grep`, tricking us into thinking "retrieval doesn't help" when our retriever had never even compiled once.

![Retriever pollution by .adk_exec wrapper](assets/fig4-retrieval-pollution.png)

**How we fixed it for good**:
- We stopped trusting ad-hoc scripts and locked our invariants into automated tests ([`tests/test_mle_pipeline.py`](../tests/test_mle_pipeline.py) and [`tests/test_arm_builder.py`](../tests/test_arm_builder.py))—including a hard assertion that `locate_script.py` contains zero raw backslashes (`chr(92)`), parses cleanly via `ast.parse`, and executes end-to-end against synthetic repos.
- We excluded dotfiles and harness wrappers from indexing and fixed root-directory resolution (`resolve_root`) so small repositories stopped falling back to `Path.cwd()`.
- We studied the anatomy of real gold patches before rewriting a single prompt: they were overwhelmingly small (`median 4 changed lines`), single-file, and **surgical in-place edits** rather than big appended helper functions.

---

## 2. Solving Code Navigation: Engineering `content-scout`

Once our harness was trustworthy, watching agent trajectories revealed the #1 reason the 31B model failed: **localization drift**. Left with standard `grep` and `search_files`, the agent routinely burned 10+ tool calls wandering around a repository before ever opening the right function. Worse, the competition's pre-built code graphs omitted `async` functions—leaving blind spots right in the middle of async frameworks like FastAPI and HTTPX.

So we built **`content-scout`** ([`mle_pipeline/locate_script.py`](../mle_pipeline/locate_script.py))—a deterministic, zero-dependency, single-call code locator designed specifically for a tight context and tool budget:

- **Noise stripping**: Strips GitHub PR template checklists, HTML comments, URLs, and boilerplate so generic words (`issue`, `checkbox`, `github`) don't swamp real identifiers.
- **Identifier sub-tokenization & traceback anchoring**: Splits camelCase and snake_case (`FileProxy` → `file`, `proxy`) and boosts files/symbols explicitly named in tracebacks.
- **Two-stage ranking**:
  1. **Stage 1 (File BM25)** ranks candidate files across the repo (with `docs_src/` first-line routing for documentation-example tasks).
  2. **Stage 2 (AST Symbol-Block BM25)** parses the top-25 files via Python's `ast` module—including `AsyncFunctionDef`—scores individual functions/classes with corpus-IDF line weights, and emits **dual disjoint line windows** so the agent knows *exact* line ranges to read.
- **Compact output**: Formats the entire localization report into **~1.1 KB** so it barely dents the model's context window.

Across our 35-task Python cohort (`cohort35_py_cache.json`), `content-scout` `V3+` ran in `19.58s` total and put the gold file in the top 3 **88.6% of the time** (top 5: **97.1%**), while jumping exact line-window hits (`Window@3`) from **34.3% → 68.6%**.

<details>
<summary><strong>Real <code>content-scout</code> <code>V3+</code> output (~1.1 KB, 0.77s across 151 files)</strong></summary>

```text
$ python mle_pipeline/locate_script.py --root . --query "SequentialAgent scope_adapter_to_edit_only isolate edit_lora_v2 validate_arm_bundle"
# indexed 151 files in 0.77s
 1. 0.6652  mle_pipeline/arm_builder.py | ArmSpec L137-187,L199-278 | ev:L155,L239,L493
 2. 0.5331  mle_pipeline/generate_cohort_notebook.py | build_cohort_notebook L51-200 | ev:L95,L333,L412
 3. 0.4533  tools/preflight_submission.py | validate L22-95,L96-142 | ev:L42,L43,L25
 4. 0.4253  experiments/cells/CELL-132-g25-d3-edit-lora.py | AGENT_YAML L11-43 | ev:L22,L17,L48
 5. 0.4139  experiments/cells/CELL-102-isolate-edit-context.py | _run L45-109 | ev:L97,L108,L34
...
Tip: read_file rank 1-3 with exact Lstart-Lend (<=150 lines).
```

</details>

---

## 3. Agent Design: Why Prompt Discipline & Empirical Guards Beat Complex Topologies

Early on, we assumed a multi-agent setup (`locate → edit → verify` with separate base-model sub-agents) would naturally outperform a single agent. **Testing proved us wrong.**

![Topology invariance across seven arms](assets/fig3-topology-invariance.png)

Across seven different topologies (`D3`, `G15`, `G18–G21`, `G26`), the **exact same tasks resolved** regardless of how we wired the base model. Splitting one base model into three base sub-agents didn't solve localization drift or bad edits—it just added handoff overhead.

We also learned not to guess safety limits. At one point we almost shipped a strict 12-turn cutoff to prevent runaway loops—until we plotted 40 real runs and realized a 12-turn ceiling would have killed **17 of our 25 working solutions** right before they finished:

![Guard calibration against 40 runs](assets/fig2-guard-calibration.png)

**How we reshaped the base agent (`G37`)**:
- **Trimmed the toolset to 6 core tools**: `read_file`, `edit_file`, `write_file`, `run_command`, `search_files`, `grep_search`—removing noisy or unused tools that distracted the model.
- **Built pacing into the workflow**: Instead of hard-killing at turn 12, we guided the agent to finish locating and make its first edit by call 12 within a `28 calls / 6 min` budget.
- **Added concrete engineering priors**: `contract-copy` (always read the exact line slice before calling `edit_file`), `docs_src/` routing, and `fix-shape` guidance favoring minimal in-place edits.
- **Verified with a controlled ablation**: Stripping `G37`'s priors back to the minimal public prompt (`b3_public_prompt_base_6m`) while keeping the model, tools, and `V3+` retriever identical noticeably hurt task resolution—confirming that the prompt engineering was doing real work, not placebo.

---

## 4. Data Engineering & Fine-Tuning: The LoRA Rollercoaster (`g39` → `v2` → `v3`)

With a clean base agent and strong retrieval, the next bottleneck was **patch synthesis and `edit_file` execution**—getting a quantized 31B model (`gemma-4-31b-it-qat-w4a16-ct`) to reliably emit exact, verbatim `old_string` / `new_string` edits without hallucinating context or giving up.

We built a dedicated snapshot-grounded dataset pipeline ([`mle_pipeline/dataset_builder.py`](../mle_pipeline/dataset_builder.py) and [`mle_pipeline/patch_parser.py`](../mle_pipeline/patch_parser.py)) with strict invariants:
- Filter out test files and runner configs (`is_protected_path`) so the adapter never learns to touch tests.
- Extract real hunks directly from repository snapshots and enforce **verbatim, unique `old_string` matches** (`ensure_unique_old_string`).
- Include multi-turn error-recovery and verification-before-stop trajectories, plus canary and out-of-distribution repo holdouts ([`mle_pipeline/contracts.py`](../mle_pipeline/contracts.py)).

To avoid flying blind into full Kaggle runs, we also built an offline vLLM canary harness ([`mle_pipeline/generate_vllm_canary_notebook.py`](../mle_pipeline/generate_vllm_canary_notebook.py)) to test every adapter on the exact W4A16-CT serving stack before deploying it.

That canary + full-loop evaluation uncovered three very different failure modes across our three LoRA generations:

| Adapter | Training & Scope | What Worked | The Flaw We Hit |
| :--- | :--- | :--- | :--- |
| **`g39`** | Global `r=16` (1,198 tensors, raw diffs) | Safe formatting, didn't break the loop | **Under-triggered**: emitted `0/12` `edit_file` calls in W4A16-CT canary |
| **`v2`** | Global `r=16` (436 tensors, verbatim snapshot SFT) | **Strong editor**: `11/12` `edit_file` calls (`10/12` verbatim) in canary | **Corrupted non-edit turns**: leaked raw `<\|tool_call>` tokens in `28/35` tasks and triggered `FileEditError >= 2` retry loops in `14/35` tasks |
| **`v3`** | Global `r=8`, top layers `44..59` (`65.4 MB`) | **Spotless formatting**: `0` tag leaks, `0` `\ufffd` across 6-turn gate | **Over-regularized**: collapsed edit initiative to `2/12` — our canary gate caught and blocked it automatically |

This was the single sharpest ML lesson of the project: **a single-turn edit canary and a multi-turn agent loop pull in opposite directions when one LoRA controls every turn.**

---

## 5. The Breakthrough: Isolating the LoRA (`G41` / `b2_d3g6_critic_lora_6m`)

That's when everything we learned from Section 3 (topology) and Section 4 (LoRA tradeoffs) finally merged into one clean architectural insight:

> **The flaw wasn't `edit_lora_v2`—it was forcing `edit_lora_v2` to do planning, localization, and verification.**

Earlier, multi-agent splits didn't help when every stage ran the *same* base model. But once we had a specialized `edit` LoRA (`11/12` edit power) alongside a stable base model, **role separation suddenly had a real reason to exist**.

```mermaid
flowchart LR
    subgraph G40["Before: Global LoRA (G40)"]
        S1["SingleAgent (edit_lora_v2 on ALL turns)"] --> F1["28/35 tool_call leaks, 14/35 edit loops, 20.65s/call"]
    end

    subgraph G41["After: Isolated LoRA (G41 / b2_d3g6_critic_lora_6m)"]
        L["1. locate (Base Gemma 4 + V3+ content-scout)"] --> E["2. edit (edit_lora_v2, include_contents: none)"]
        E --> C["3. critic (Base Gemma 4 review + clean stop)"]
        C --> R["5/35 leaks (-82%), 1/35 loops (-93%), 12.56s/call (-39.2%)"]
    end
```

In [`mle_pipeline/arm_builder.py`](../mle_pipeline/arm_builder.py), we implemented `b2_d3g6_critic_lora_6m` (`G41`) as a 3-stage `SequentialAgent`:
1. **`locate` (Base Gemma 4 31B)**: Runs `content-scout` `V3+` + AST inspection with zero adapter interference.
2. **`edit` (`edit_lora_v2` with `include_contents: none`)**: Receives a clean, focused handoff and applies the surgical patch using `v2`'s strong verbatim `edit_file` behavior.
3. **`critic` (Base Gemma 4 31B)**: Reviews the diff, verifies cleanliness, and stops cleanly without leaking tool tokens.

On our 35-task cohort A/B evaluation (`gamma4-cohort-ab-eval v4`), isolating `v2` immediately fixed the global failure modes:
- **`<|tool_call>` token leaks**: `28/35 → 5/35` (**-82%**)
- **`FileEditError >= 2` retry loops**: `14/35 → 1/35` (**-93%**)
- **Per-call latency**: `20.65s → 12.56s` (**-39.2%**)
- **Timeout deaths**: `11 → 7` (**-36%**)

<details>
<summary><strong>Inspect the generated G41 <code>SequentialAgent</code> YAML &amp; <code>ArmSpec</code></strong> (from <code>mle_pipeline/arm_builder.py</code>)</summary>

```yaml
# Generated agent.yaml for b2_d3g6_critic_lora_6m (G41)
name: swe_baseline_agent
agent_class: SequentialAgent
description: Locate target cleanly with content-scout + AST outline, edit with isolated edit_lora, and review diff with a fresh-context critic.
sub_agents:
  - config_path: sub_agents/locate.yaml   # Base Gemma 4 31B + V3+ content-scout
  - config_path: sub_agents/edit.yaml     # Isolated edit_lora_v2 (include_contents: none)
  - config_path: sub_agents/critic.yaml   # Base Gemma 4 31B (diff review + clean stop)
```

```python
"b2_d3g6_critic_lora_6m": ArmSpec(
    name="b2_d3g6_critic_lora_6m",
    use_adapter=True,
    topology="d3_critic",
    scope_adapter_to_edit_only=True,
    include_content_scout=True,
    enhanced_prompts=True,
    thinking_budget=2048,
    max_output_tokens=8192,
    max_time_minutes=6.0,
    max_tool_calls=28,
)
```

</details>

---

## 6. The Unglamorous Systems Work That Made It Ship

Half of making a Kaggle agent competition work happens *outside* the model:
- **Reproducible bundle packaging**: [`mle_pipeline/arm_builder.py`](../mle_pipeline/arm_builder.py) generates every YAML, prompt, skill script, and adapter directory from a single typed `ArmSpec` and runs `validate_arm_bundle()` before zipping—eliminating manual copy-paste drift between experiments.
- **Notebook generation from tested Python**: Instead of hand-editing Kaggle/Colab notebooks, we generated our training, canary, and cohort A/B notebooks from version-controlled Python scripts (`generate_v2_notebook.py`, `generate_v3_notebook.py`, `generate_colab_v3_1_notebook.py`, `generate_vllm_canary_notebook.py`, `generate_cohort_notebook.py`).
- **Offline wheelhouse & preflight audits**: [`tools/wheel_compat_audit.py`](../tools/wheel_compat_audit.py) and [`tools/preflight_submission.py`](../tools/preflight_submission.py) verified Python 3.13 offline wheel compatibility and submission archive integrity before burning a daily submission slot.

---

## 7. Stepping Back: In Conversation With [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor) & What Comes Next

Reading [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor) alongside our own journey highlights how two completely different engineering lenses can look at the same static pytest grader and arrive at the same big takeaway:

- **Our lens** was building a genuinely reliable root-cause SWE agent—fixing measurement instruments, eliminating localization drift, and isolating LoRA adapters so they don't break multi-turn tool use.
- **Their writeup** exposed the other side of the coin: how **info-deficient task specs** and **static `FAIL_TO_PASS` pytest harnesses** (where runtime signals like `PYTEST_CURRENT_TEST`, `sys._getframe`, or dunder hooks can satisfy assertions without a true root-cause fix) create a gap between *passing a test* and *writing a mergeable patch*.

```mermaid
flowchart TD
    Issue["Repo at Base Commit + Issue"] --> Split{"Two Lenses on the Same Grader"}
    Split -->|"Root-Cause Agent Engineering (Ours)"| Legit["V3+ content-scout -> Isolated edit_lora_v2 -> Base critic"]
    Split -->|"Grader Surface Analysis (by-yurnero-alehandreus-conor)"| Surface["Expose info-deficient specs + static FAIL_TO_PASS bypass surface"]
    Legit --> Pytest["Static Pytest Grader (FAIL_TO_PASS / PASS_TO_PASS)"]
    Surface --> Pytest
    Pytest -->|"Pass/Fail bit conflates root fixes, naming mismatches, and hooks"| Next["Next-Gen Benchmarks: Hidden Tests (EvilGenie) + Mergeability Judge (FrontierCode 2.0 / SWE Atlas)"]
```

### Where We Would Take This Next
1. **Closed-loop `critic` with bounded self-repair**: Give `G41`'s `critic` a single bounded retry edge (`<= 2` attempts) that runs targeted `pytest` and hands the exact traceback back to a fresh `edit` turn when a patch misses an edge case.
2. **Execution-verified preference tuning (DPO / GRPO) on the isolated `edit` stage**: Train the `edit` LoRA directly on preference pairs scored by real `vLLM` + `pytest` pass/fail + zero `<|tool_call>` leaks, while keeping `locate` and `critic` frozen on the base model.
3. **AST-scoped diff guard**: Automatically reject patches that touch unrelated files or introduce suspicious reflection/dunder hooks (`sys._getframe`, `PYTEST_CURRENT_TEST`, global `__eq__` overrides).
4. **Harder, mergeability-aware benchmarks**: Combining hidden grading tests (*EvilGenie*), maintainer-style mergeability evaluation (*FrontierCode 2.0*), and semantic patch-integrity judges (*SWE Atlas*) so SWE benchmarks reward genuine software engineering end-to-end.

---

## 8. What We'd Do Differently (Honest Retrospective)

Looking back at the full arc—and seeing what top teams like [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor) figured out—there are four things we would change if we started over tomorrow:

1. **Lock container parity in Week 1, not Arm 30**: Running gold patches inside the exact official `python:3.13-slim` container on Day 1 would have caught our 4 harness bugs immediately and freed weeks of iteration time.
2. **Treat spec ambiguity as a first-class engineering problem**: We focused heavily on finding the right file (`content-scout`) and emitting clean verbatim edits, but didn't systematically guard against under-specified ("info-deficient") prompts—like ambiguous symbol/argument names or missing `__init__.py` re-exports—during verification.
3. **Make budgets difficulty-aware and verification closed-loop**: Every task received the same uniform pacing (`edit by call 12`, `6m / 28c`) and a single-pass `critic`. Triaging easy tasks to finish in 60–90s while giving hard tasks a bounded `pytest → traceback → retry` loop (`<= 2` retries) is a much better use of wall-clock compute.
4. **Move from static SFT to execution-verified multi-turn training (RFT / DPO / GRPO)**: Static SFT forced us to trade off edit initiative (`v2`) against multi-turn tool-call stability (`v3`). Filtering or scoring multi-turn trajectories on *actual `pytest` pass/fail + zero tool-call leaks + concise reasoning tokens* would solve both directly in the weights.

---

## 9. Four Lessons We're Taking Forward

1. **Test your ruler on Day 1**: Run gold patches through your local harness in the exact target container before trusting any ablation.
2. **Give the LLM deterministic eyes**: A fast, two-stage AST/BM25 locator (`~1 KB` output) beats 10 turns of blind `grep` every time.
3. **Don't let a specialized LoRA drive every turn**: Isolate edit-trained adapters to the `edit` stage (`include_contents: none`) and let the base model handle planning, retrieval, and review.
4. **Gate every adapter on *both* initiative and stability**: Canary tests that only check formatting ship timid models (`v3`); canaries that only check single-turn edits ship unstable loops (`v2`). You need both.

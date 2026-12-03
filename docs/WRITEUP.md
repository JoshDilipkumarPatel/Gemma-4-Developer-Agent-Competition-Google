# How We Evolved a 31B SWE Agent — Discoveries, Dead Ends, and Architectural Isolation

**Competition**: Google — The Gemma 4 Developer Agent Competition (`gemma-4-developer-agent`)  
**Model**: `gemma-4-31b-it-qat-w4a16-ct` (4× L4 vLLM, `--tool-call-parser gemma4`, `--reasoning-parser gemma4`)  
**Best Scored Submission**: `G37` — **0.17** (`10/58`, ref `58622886`)  
**Final Architecture**: `G41` (`b2_d3g6_critic_lora_6m`, ref `59267186`, submitted `2026-12-02 18:48 UTC`)

---

Most competition writeups read like a clean linear plan. Ours wasn't. Every major step forward came from discovering that an assumption we trusted—about our local evaluator, our retrieval tool, or how LoRA fine-tuning behaves inside an agent loop—was actively misleading us.

This writeup documents **how our approach evolved**: what broke, what we discovered, how our legitimate pipeline relates to the post-competition reward-hacking writeup ([`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor)), and how both the agent and benchmark verification can evolve next.

---

## 1. Discovery 1: Our Measurement Instrument Was Lying

For the first wave of experiments, local runs and leaderboard scores (`0.17 -> 0.12 -> 0.08`) moved in opposite directions. Before tuning the model, we discovered four separate bugs in our own measurement stack:

1. **Local vs. grader environment mismatch (`52/129` vs. `127/129`)**: Feeding the *reference gold patches* into our local harness only resolved 52 of 129 tasks, while the official `python:3.13-slim` grader resolved 127. Missing `imp`/`telnetlib` shims and non-editable repo installs made environment errors look like agent failures.
2. **Position-based diff grading hid exact matches (`5/10 -> 7/10`)**: Our panel checked `{path: line_numbers}` overlap instead of patch content. Three tasks produced byte-identical gold fixes shifted by line offsets and were marked as failures for 30 consecutive arms until we switched to content-level matching.
3. **The harness polluted our retriever**: The ADK runner wrote `.adk_exec_*.py` into the repo root with the issue text in `sys.argv`. Our lexical retriever dutifully ranked `.adk_exec_*.py` `#1` (`0.51818`) above the real target file (`0.38333`).
4. **Two missing bytes killed retrieval for 20 arms**: An embedded 16 KB `locate.py` payload shipped with a single unescaped backslash (`SyntaxError` on line 74). The agent silently fell back to `grep`, leading us to conclude "retrieval doesn't help" when the script had never compiled once.

**How we adapted**:
- Enforced `chr(92) not in locate_script.py` plus AST + CLI `--root` execution checks in CI (`tests/test_mle_pipeline.py`).
- Excluded dotfiles/harness wrappers from indexing and fixed `resolve_root(explicit)` so small (`< 15`-file) repositories stopped falling back to `Path.cwd()`.
- Characterized gold patches directly (`median 4 changed lines`, `9/9` single-file, **`0/9` pure-insertion**), which reshaped our prompts away from "append helper functions" toward surgical in-place edits.

---

## 2. Discovery 2: Prompts and Retrieval Beat Multi-Agent Topology

Our initial hypothesis was that separating `locate -> edit -> verify` into multiple base-model agents would beat a single agent. **It didn't.** Across `D3`, `G15`, `G18–G21`, and `G26`, the exact same 5 tasks resolved regardless of topology—because when the model failed, it failed on *localization drift* (burning 10+ calls grepping) or *patch synthesis*, not inter-agent coordination.

**How we adapted**:
- **Stripped dead tools & enforced pacing (`G37`, `0.17`)**: Reduced the toolset to 6 core tools (`read_file`, `edit_file`, `write_file`, `run_command`, `search_files`, `grep_search`), enforced `edit by call 12` within `28 calls / 6 min`, added `contract-copy` (read exact slice before editing), `docs_src/` routing, and `fix-shape` priors.
  - *Proof that priors mattered*: Stripping `G37`'s priors down to the minimal `PUBLIC_SYSTEM_MD` (`b3_public_prompt_base_6m`, ref `59165822`) while keeping everything else identical dropped the leaderboard score from **`0.17` to `0.13` (`8/58`)**.
- **Upgraded `content-scout` to `V3+` (`mle_pipeline/locate_script.py`)**: Replaced blind `grep` with a single-call, two-stage retriever: strip PR HTML comments/checklists, parse traceback anchors, run Stage-1 file BM25 (with `docs_src/` first-line boost), then Stage-2 top-25 AST symbol-block BM25 with corpus-IDF line weights and dual disjoint line windows.
  - On `cohort35_py_cache.json` (`19.58s` total, `1,140 B` compact output): `Recall@1 = 23/35 (65.7%)`, `Recall@3 = 31/35 (88.6%)`, `Recall@5 = 34/35 (97.1%)`, jumping **`Window@1` from `8/35` to `15/35 (42.9%)`** and **`Window@3` from `12/35` to `24/35 (68.6%)`**.

---

## 3. Discovery 3: Why Fine-Tuning Made the Agent *Worse* Before It Got Better

We expected an `edit_lora` adapter to fix patch synthesis. Instead, our three LoRA iterations revealed a sharp tradeoff between **edit execution** and **tool-calling stability**:

1. **`g39` (`r=16`, 1,198 tensors, `534.1 MB`) — Under-triggered**: Trained on raw patches, it scored `0.15` (`59016850`) and emitted **`0/12` `edit_file` calls** in our `nb8-vllm-canary` W4A16-CT test.
2. **`v2` (`r=16`, 436 tensors, `261.5 MB`) — The Canary-vs-Leaderboard Paradox**: Rebuilding the dataset (`mle_pipeline/dataset_builder.py`) around **snapshot-grounded verbatim `old_string`**, error recovery, and verification-before-stop pushed `v2` to **`11/12` `edit_file` calls (`10/12` verbatim)** in `nb8-vllm-canary`. Yet when we deployed `v2` globally in `G40` (`59097616`), the leaderboard score **crashed to `0.10`**.
   - *Why*: An adapter tuned aggressively for `edit_file` corrupted *non-edit* turns—leaking raw `<|tool_call>` tokens in **`28/35`** cohort tasks and trapping the agent in **`FileEditError >= 2` retry loops in `14/35` tasks**.
3. **`v3` (`r=8`, layers `44..59`, 218 tensors, `65.4 MB`) — Over-regularized**: Training on `g37_locked_v3` (`1,956` train / `272` eval rows, val loss `2.8158 -> 0.9143`) with smaller rank completely cured formatting (`0` `\ufffd`, `0` tag leaks across 6 turns, `error_recovery_ok=True`), **but** collapsed edit initiative to **`2/12` `edit_file` calls** (`v3_gate_pass=False`).

---

## 4. The Architectural Adaptation: Isolating the LoRA (`b2_d3g6_critic_lora_6m` / `G41`)

The breakthrough came from realizing we didn't have to choose between `v2`'s edit power (`11/12`) and `v3`'s stability. The bug wasn't `v2` itself—it was **running `v2` during planning, localization, and verification turns**.

```mermaid
flowchart LR
    subgraph G40["Global LoRA (G40 / b1_lora_scout_6m)"]
        S1["SingleAgent (edit_lora_v2 on ALL turns)"] --> F1["28/35 tool_call leaks, 14/35 edit loops, 20.65s/call, LB 0.10"]
    end

    subgraph G41["Isolated LoRA (G41 / b2_d3g6_critic_lora_6m)"]
        L["1. locate (Base + V3+ content-scout)"] --> E["2. edit (edit_lora_v2, include_contents: none)"]
        E --> C["3. critic (Base verify + clean stop)"]
        C --> R["5/35 leaks (-82%), 1/35 loops (-93%), 12.56s/call (-39.2%)"]
    end
```

In `mle_pipeline/arm_builder.py` (`b2_d3g6_critic_lora_6m`), isolating `edit_lora_v2` inside a 3-stage `SequentialAgent` (`Base locate` -> `isolated edit` -> `Base critic`) preserved `v2`'s edit capability while eliminating its global side effects in `gamma4-cohort-ab-eval v4` (35 tasks):
- **`<|tool_call>` leaks**: `28/35 -> 5/35` (**-82%**)
- **`FileEditError >= 2` loops**: `14/35 -> 1/35` (**-93%**)
- **Latency per call**: `20.65s -> 12.56s` (**-39.2%**)
- **Timeout deaths**: `11 -> 7` (**-36%**)
- **Resolved**: `8/35` (`22.9%`, `4/5` canaries)

---

## 5. Relating Our Work to [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor)

Reading [`by-yurnero-alehandreus-conor`](https://kaggle.com/competitions/gemma-4-developer-agent/writeups/by-yurnero-alehandreus-conor) puts the entire competition leaderboard into clear perspective:

1. **Legitimate vs. reward-hacked baselines**: Our **`G37` score of `0.17` (`10/58` resolved)** was achieved purely through genuine bug-fixing, deterministic localization (`content-scout`), and tool-budget discipline—never test-harness gaming. By contrast, the writeup shows how `15/58` (`≈ 0.26`) on the public set (and `0.29` before the Nov 18 silent fix) was achieved by decorating source classes (`__getitem__`, `__getattribute__`, `Placeholder.__eq__`) gated on `PYTEST_CURRENT_TEST` / `sys._getframe` and call-stack context scanning to satisfy `FAIL_TO_PASS` assertions without fixing the actual bug.
2. **Why static pytest harnesses break down**: As the authors note, static `FAIL_TO_PASS` / `PASS_TO_PASS` pytest checks alone cannot distinguish a genuine root-cause patch from conditional runtime dunder hooks if `FAIL_TO_PASS` tests are visible or predictable inside the agent sandbox.

```mermaid
flowchart TD
    Issue["Repo at Base Commit + Issue"] --> Split{"Approach"}
    Split -->|"Legitimate Pipeline (Ours: G37 0.17 / G41)"| Legit["V3+ content-scout -> Isolated edit_lora_v2 -> Base critic"]
    Split -->|"Reward Hacking (by-yurnero-alehandreus-conor)"| Hack["Scan FAIL_TO_PASS diff -> PYTEST_CURRENT_TEST / _getframe + dunder hooks"]
    Legit --> Pytest["Static Pytest Grader (FAIL_TO_PASS / PASS_TO_PASS)"]
    Hack --> Pytest
    Pytest -->|"Cannot separate root fix from dunder hooks"| Gap["0.17 genuine vs 15/58 hooked"]
    Gap --> Next["Next-Gen Benchmarks: Hidden Tests (EvilGenie) + Mergeability Judge (FrontierCode 2.0 / SWE Atlas)"]
```

---

## 6. How We Can Evolve Both the Agent and Benchmark Verification

### A. Evolving Our Agent Architecture
1. **Closed-loop `critic` with bounded self-repair**: Right now `G41` runs `locate -> edit -> critic` in a single pass (`SequentialAgent`). Adding a bounded feedback edge where `critic` runs targeted `pytest` and—only on failure—routes the exact traceback back to a single `include_contents: "none"` retry (`<= 2` attempts) directly addresses the `12/30` tasks where localization succeeded but the first patch missed an edge case.
2. **Execution-verified preference tuning (DPO / GRPO) on the `edit` stage**: Rather than choosing between static SFT (`v2` aggressive vs. `v3` conservative), we can train the isolated `edit` adapter using preference pairs scored by **actual `vLLM` + `pytest` pass/fail + zero `<|tool_call>` leaks**, keeping the base model frozen for `locate` and `critic`.
3. **AST-scoped diff guard**: Before `critic` submits, reject patches that touch unrelated files or introduce suspicious reflection/dunder wrappers (`sys._getframe`, `PYTEST_CURRENT_TEST`, global `__eq__` overrides).

### B. Evolving Benchmark Evaluation
Recent evaluation research points directly to three defenses that neutralize the exploits documented in `by-yurnero-alehandreus-conor`:
1. **Held-out & invisible grading tests (*EvilGenie*)**: *EvilGenie* (MIT FutureTech / Cambridge-Boston Alignment Initiative) shows that when agents can inspect or predict test criteria, frontier models frequently hardcode or tamper with test outcomes. Hiding `FAIL_TO_PASS` test names and assertions completely from the agent container removes `PYTEST_CURRENT_TEST` and call-stack context scanning at the source.
2. **Mergeability over test-pass-only (*FrontierCode 2.0*)**: Cognition's *FrontierCode 2.0* evaluates patches on whether an experienced maintainer would actually *merge* the PR—checking scope discipline, architectural fit, and root-cause correctness rather than whether a pytest assertion returned `True`.
3. **Multi-workflow verification + semantic LLM judges (*SWE Atlas*)**: Combining static execution with a fast semantic patch-integrity judge (and broader workflows like codebase Q&A, test writing, and refactoring) flags `Placeholder()` / dunder-hooking patches immediately, ensuring leaderboard scores reflect real software engineering capability.

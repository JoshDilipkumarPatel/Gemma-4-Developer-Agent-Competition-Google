# How We Evolved a 31B SWE Agent — Discoveries, Dead Ends, and Architectural Isolation

**Competition**: Google — The Gemma 4 Developer Agent Competition (`gemma-4-developer-agent`)  
**Model**: `gemma-4-31b-it-qat-w4a16-ct` (4× L4 vLLM, `--tool-call-parser gemma4`, `--reasoning-parser gemma4`)  
**Best Scored Submission**: `G37` — **0.17** (`10/58`, ref `58622886`)  
**Final Architecture**: `G41` (`b2_d3g6_critic_lora_6m`, ref `59267186`, submitted `2026-12-02 18:48 UTC`)

---

Most competition writeups read like a clean linear plan. Ours wasn't. Every major step forward came from discovering that an assumption we trusted—about our local evaluator, our retrieval tool, or how LoRA fine-tuning behaves inside an agent loop—was actively misleading us.

This writeup documents **how our approach evolved**: what broke, what we discovered, and how we adapted under a `6-minute / 28-call` runtime budget.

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

In `mle_pipeline/arm_builder.py` (`b2_d3g6_critic_lora_6m`), we moved `edit_lora_v2` into a **context-isolated `SequentialAgent`**:
1. **`locate` (Base model + `V3+` `content-scout`)**: No adapter loaded; clean tool calling and reading.
2. **`edit` (`edit_lora_v2`, `include_contents: "none"`)**: Sees *only* the localized context and focused edit instruction, applies the surgical `edit_file`, and exits.
3. **`critic` (Base model)**: Runs verification and terminates cleanly.

In `gamma4-cohort-ab-eval v4` (35 tasks), isolating `v2` vs. running `v2` globally (`b1_lora_scout_6m`):
- **`<|tool_call>` leaks**: `28/35 -> 5/35` (**-82%**)
- **`FileEditError >= 2` loops**: `14/35 -> 1/35` (**-93%**)
- **Latency per call**: `20.65s -> 12.56s` (**-39.2%**)
- **Timeout deaths**: `11 -> 7` (**-36%**)
- **Resolved**: `8/35` (`22.9%`, `4/5` canaries)

This isolated `b2_d3g6_critic_lora_6m` + `v2` bundle (`submission.zip`, `241,903,133 B`, SHA-256 `41beabb80d68...`) became our final submission `G41` (`59267186`).

---

## 5. What the Leaderboard Revealed About Benchmark Design

Our `0.17` (`10/58`) score on `G37` came entirely from legitimate issue resolution. Post-competition disclosures on `gemma-4-developer-agent` and `SWE-rebench` showed why top scores (`0.29` before the Nov 18 silent fix, and `15/58 ≈ 0.26` afterward) pulled ahead: conditional runtime hooking (`PYTEST_CURRENT_TEST`, `sys._getframe`, and `__getitem__`/`__getattribute__`/`Placeholder.__eq__` decorators) can satisfy static `FAIL_TO_PASS` pytest assertions without fixing the underlying bug.

The takeaway mirrors what our own pipeline taught us at a smaller scale: **you only get what your evaluation instrument actually measures.** Static unit-test harnesses without hidden tests or semantic patch-integrity judges (e.g., FrontierCode 2.0, EvilGenie, SWE Atlas) will always remain vulnerable to runtime test-gaming—while for genuine SWE agents on quantised 31B models, deterministic first-turn localization (`content-scout` `V3+`), explicit workflow priors, and **isolated LoRA execution (`include_contents: "none"`)** are what actually prevent self-sabotage.

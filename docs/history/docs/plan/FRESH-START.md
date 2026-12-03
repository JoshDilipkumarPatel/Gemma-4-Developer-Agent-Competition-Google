# Fresh start — what we inherit, what we drop, and where we begin

Written 12 Oct 2026 after reading:
- **the competition dataset** (20.4 GiB, 524 entries) → [data/competition/README.md](../../data/competition/README.md)
- **your working notebook v12** (115 cells) → [evidence/reference/gamma-mr-not-gamer-v12.ipynb](../../evidence/reference/gamma-mr-not-gamer-v12.ipynb)
- **your five Kaggle datasets** → [data/user-datasets/README.md](../../data/user-datasets/README.md)
- the research corpus in [docs/](..)

---

## 1. What your notebook already solved — and we keep

Your v12 is not a first attempt; it is a well-engineered harness. These parts are hard-won and should survive the reset:

| Cell | What it does | Why we keep it |
|---|---|---|
| **1** | Refuses to run unless the accelerator is an L4 with ≥20 GB | The single setting that makes every later cell confusing when wrong |
| **2** | Installs the wheelhouse **tag-filtered for this interpreter**, plus the cp313 fill, offline-first with phase timing | This is exactly right — and it is why your `wheels` dataset exists |
| **3** | Pins **torch 2.10.0 / torchvision 0.25.0 / torchaudio 2.10.0 (cu128)** from an attached dataset | Without it the image torch mismatches vLLM → undefined symbol. This is what `tourch-off-cutless` is for |
| **4** | Installs the shipped bundle, asserts all 12 files land, checks `skills/repo-scout/scripts/locate.py` is 17,755 chars | Catches a silently-empty bundle before it costs a run |
| **5** | Repairs `sampling.yaml` if a stale cell stripped `thinking_level` or `top_k` | Exactly the defect I flagged in the older bundle — already handled |
| **6–7** | vLLM server (TP=4, ~6 min) + a response check | Matches the scorer's documented config |
| **8** | Writes the **shipped budget: 4.5 min / 30 calls / 300 s / 60 turns** and asserts it parses the way the panel runner reads it | 4.5 min sits safely under the 6.0 min/task scored allowance |
| **9** | Panel runner → `panel_last.json`; one-task smoke by default, 20-task fair sample below | The experiment loop |
| **10** | **Scorecard + acceptance bar** + whether `repo-scout` returned candidates | This is our measurement instrument — we extend it, not replace it |
| **11–13** | Trace inspection (ATIF schema), tool usage per task, per-task time breakdown | Free ablations once wired into the run ledger |

**The architectural shift you already made matters most:** you moved localisation out of notebook cells and into a **skill** — `skills/repo-scout/scripts/locate.py` — invoked by the agent through `run_skill_script`. That is the right shape for this harness:

- the tool/model/callback registries are **closed**, so a skill is the only place to put real logic;
- it keeps candidate-file junk out of the root agent's context;
- and it is a **shippable artifact**, so it survives into the scored run.

## 2. What is superseded — and what to salvage from it

You marked **Appendix A** "SUPERSEDED, do not run": the graph-index builders, TF-IDF/hybrid retrievers and hand-written prompts. Running them would overwrite `prompts/system.md` and rebuild `submission.zip` from an older baseline, undoing §2.

**Agreed — but the findings are not wasted.** Those cells produced:
- a snapshot file catalogue and **symbol → file mapping**,
- **file recall@1/@3/@5** for a source-first TF-IDF + graph-expansion hybrid,
- an inventory of **file-level misses**.

That is precisely the **L-gate ablation** the plan calls for, and it is independent of the agent. We should re-express it as a clean, standalone analysis (not notebook cells that mutate the submission), and it becomes:
- the baseline that `repo-scout` has to beat,
- paper ablation A2/A3 (lexical vs dense vs hybrid; expansion vs rewriting).

Your `gamma4-reranker-data` dataset is the same measurement in frozen form: **129 tasks × 10 candidates, recall@10 = 82.9%** (107/129). That is a concrete number we can improve against.

## 3. What I still need from you

The notebook references an artifact I do **not** have:

| Needed | Why | Where |
|---|---|---|
| **`dist/submission.zip`** with `skills/repo-scout/scripts/locate.py` (17,755 chars) | This is your **current shipped bundle**. What I pulled from Kaggle (`gemma4dev-submission`, v2) is an **older** bundle with no `skills/` directory at all | Your local machine / the `gemma4dev-submission` dataset if you re-upload it |
| **`gamma-mr-not-gamer-training.ipynb`** | The LoRA cells (purge, 68, 70, 71, 72, 69) live there. Phase 5 depends on it | Your local machine |
| **The script that generated `gamma4-reranker-data`** | So the benchmark can be regenerated as the retriever changes, rather than being a frozen one-off | Your local machine |
| **Your latest `panel_last.json` / scorecard output** | Tells me where you actually stand — how many of the 20-task sample resolve, and what the acceptance bar is numerically | Your local machine |
| **What "the acceptance bar" is** | Cell 78 names it but I cannot see the thresholds | Same |

Until I have the bundle, I cannot tell whether `repo-scout` is the thing to iterate on or the thing to replace.

## 4. The fresh architecture

Your infrastructure answers "how do we run things". The research corpus answers "what should run". Marrying them:

```
ENVIRONMENT  (keep from v12)      L4 guard → tag-filtered wheelhouse + cp313 fill
                                  → torch pin → server → budget assert
MEASUREMENT  (extend v12)         panel runner → run ledger → scorecard
                                  + per-task verdicts, token/call/time, L-gate recall
AGENT        (rebuild)            ADK bundle = agent.yaml + prompts + skills
  L  locate   skills/repo-scout   lexical seed → structural expansion → evidence set
  E  package  prompt + skill      ordering, masking (not summarising), ≤50% window
  F  format   prompt + validator  pre-dispatch tool-name check; edit discipline
  P  repair   prompt              bounded loop, forced submit_patch, no scratch in /workspace
  A  allocate eval_config + loop  per-task deadline, early stop, depth pass
PAPER        (instrument)         the above, measured as a paired × repeated × graded study
```

### The four priorities, in order of evidence strength

1. **Format discipline (F).** Highest certainty, cheapest. This checkpoint at INT4 amplifies tool-name hallucination **2.5×** while aggregate scores look lossless; the harness README also documents `<|tool_call>` truncation from oversized `edit_file` payloads. A pre-dispatch tool validator is a *skill*, which we can ship and they cannot.
2. **Evidence packaging (E).** Wrapper choice is worth up to **+14–15 pp** on full-precision models and is **unstudied at 4-bit / 32K**. Mostly prompt and skill work — nearly free.
3. **Localisation (L) as a gate, not a goal.** You are at 82.9% recall@10; the gate is ~85%. Oracle localisation only buys ~6–14 pp, so **do not over-invest past the gate**.
4. **Allocation (A).** The identified research gap: no published method does budget-aware sequencing for a sequential coding-agent fleet. Your panel runner is already the substrate.

### What "fresh" means concretely

Not a rewrite of the environment. A **reset of the agent and the measurement discipline**:

- **Stop tuning prompts inside the notebook.** Prompts and skills become versioned files in the bundle, and every change is an assignment in the run ledger.
- **Every run produces a row**, not just a score: task, resolved, tool calls, wall time, prompt tokens, out-of-list tool names, whether the gold-touched file entered the evidence set.
- **Paired comparisons only.** At 58 public tasks, 1 task = 1.7 pp; identical reruns have differed by 2 tasks. Adopt a change only if it wins **≥2 tasks** on the paired dev set.
- **Adapters last, and canary-gated.** Your `train-wheels` + `tourch-off-cutless` make the training path feasible, but the adapter path has repeatedly failed silently on the scorer. No adapter ships without a logit canary and a scored run that beats the no-adapter bundle.

## 5. First three moves

1. **Get me `dist/submission.zip`.** I will diff it against the older Kaggle bundle, map `repo-scout`, and tell you exactly what the current agent does end-to-end.
2. **Turn the scorecard into the run ledger.** One JSON row per task per run; then every later comparison is mechanical instead of anecdotal.
3. **Freeze the L baseline properly.** Re-run your TF-IDF/graph hybrid on all 129 tasks as a *standalone* script against `tasks.jsonl` + `graphs/`, and report recall@1/3/5/10. That number is the gate `repo-scout` must clear, and the first row of the paper's ablation table.

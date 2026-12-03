# Can the agent work in parallel? — the council idea

Short answer: **yes, and the wall-clock cost is smaller than it looks — but editing in
parallel is unsafe with one workspace.** The workable design is *propose in parallel,
apply once.*

---

## What the harness allows

`HARNESS_README` §2.3, supported `agent_class` values:

| class | behaviour |
|---|---|
| `LlmAgent` | a single model call with tools |
| `SequentialAgent` | `sub_agents` run in order |
| **`ParallelAgent`** | **`sub_agents` run concurrently in isolated branches** |
| `LoopAgent` | `sub_agents` repeat up to `max_iterations` |

So a council is expressible. No hack needed.

## Why it is cheaper than 3x

§3.1: **one vLLM instance, `tensor_parallel_size = 4`.** The model is sharded across all four
L4s, so there is no second replica — parallel requests are served by **continuous batching**,
which shares decode steps between requests.

| | wall clock |
|---|---|
| 1 branch generating 2048 thinking tokens | ~20-30 s (our measured rate) |
| 3 branches, batched | **~30-45 s, not 20-30 x 3** |
| 3 branches if batching failed | ~60-90 s |

Memory: ~17 GB of weights across 4 GPUs leaves roughly 50-60 GB of KV cache. Three
sequences at 32,768 tokens is plausible; eight would not be. **Three is the safe number.**

## The three blockers

1. **One workspace.** Every branch shares `/workspace`. Three branches calling `edit_file` on
   the same file corrupt each other and the diff.
2. **One tool budget.** `max_tool_calls` is session-global. Three branches each spending calls
   is three times the budget, and 5 tasks already die on the clock.
3. **One turn budget.** `max_turns` is shared too.

**So the council must not act. It must only think.**

## The design that works

```
locate   (1 agent, normal)
   |
   +-- edit-council  ParallelAgent
   |      branch A: toolless, receives {locate_report}, outputs a proposed diff as text
   |      branch B: same, temperature kept at 0.2 but a different seed
   |      branch C: same
   |
   +-- apply        (1 agent, tools: edit_file)
          reads all three proposals, takes the agreement, applies it
```

* The branches have **no tools**, so they cannot touch the workspace or spend calls.
* Each writes to its own `output_key` (`proposal_a`, `proposal_b`, `proposal_c`).
* The apply stage sees the three and picks the majority. That is ordinary self-consistency.

Cost: three edit-stage generations instead of one, roughly **+20-30 s of wall clock**, and
**zero extra tool calls**.

## Where this would help, and where it would not

**Self-consistency helps when the model is uncertain between plausible answers.** It does not
help when the model is missing the insight.

Look at the four gold patches again:

| task | the fix | would 3 samples find it? |
|---|---|---|
| rich_3882 | `markup=True` | already resolved |
| requests_7205 | `and any(_netrc)` | maybe - the model must know an empty netrc is truthy |
| requests_7328 | `hist[1:]` -> `hist[:]` | **unlikely** - needs reading how `hist` is built |
| requests_7502 | `or hasattr(fp, "read")` | maybe - the issue says `__getattr__`-based |

**The honest expectation is small.** Two of the three failures need more understanding, not
more samples. A council would more likely help on tasks where the model already sees two
reasonable fixes and picks one.

## The better use of parallelism, given our data

Cell 99 measured **4 RIGHT REGION, 5 NO PATCH, 0 wrong file**. Localization is solved and the
remaining losses are (a) never editing and (b) editing the right place wrongly.

For (a) - the five NO PATCH tasks - the cause was the clock, not judgement. Parallelism cannot
help a task that never reached the edit.

For (b) - a council is a reasonable experiment, and it is cheap to run because the branches
spend no tool calls.

## A cheaper parallel idea worth trying first

`HARNESS_README` gotcha #4 recommends `AgentTool` with `skip_summarization: true` to isolate
context. That is delegation, not duplication: one read-only analyser reads several symbols at
once and returns a summary, keeping the main agent's context small. Given that our payload
problem was **context size**, that may be worth more than a vote.

## Verdict

Worth one panel as an experiment, not as the next main change. If the panel shows the
RIGHT-REGION failures flipping, keep it. If they do not, the failure is understanding and the
answer is more context in the prompt, not more samples.
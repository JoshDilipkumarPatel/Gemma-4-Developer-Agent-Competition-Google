# The "many dimensions, compressed into one layer" idea — a research brief

**Honest note first:** I do not have your original message about this. The conversation was
compacted and it is not in my notes. What follows is *not* a reconstruction of what you said —
it is the technical space your description lands in, with the correct names, so the deep
research hits real literature instead of guesses.

---

## Your description, restated as a hypothesis

> A model has several *dimensions*, each dedicated to something — one for thinking, one for
> research, one for another capability. The best weights for each live in a different place in
> that space. Then something **compresses all of those into one single layer**, and the
> specialisation is flattened.

That is a coherent architectural claim. It maps onto **four** distinct bodies of work, and they
are often confused with each other. The names, so you can search properly:

| # | the idea | the field name | key terms to search |
|---|---|---|---|
| 1 | separate experts for separate capabilities | **Mixture of Experts (MoE)** | sparse MoE, top-k routing, expert parallelism, load balancing |
| 2 | more features than dimensions, packed and overlapping | **Superposition / polysemanticity** | Anthropic *Towards Monosemanticity*, sparse autoencoders, feature directions |
| 3 | different skills live in different weight directions, then merged | **Model merging / task arithmetic** | task vectors, TIES-Merging, DARE, model soups, LoRA merging |
| 4 | precision is thrown away to make it fit | **Quantization** | QAT, W4A16, compressed-tensors, GPTQ/AWQ, int4 |

**Reading 1 is almost certainly the one you mean**, because Gemma 4 ships both halves of the
comparison inside one model family.

---

## Why Gemma 4 is the perfect case — it has both designs side by side

From our own `docs/model/gemma4.md`, sourced to the model cards and arXiv:2607.02770:

| | **26B A4B** | **31B** |
|---|---|---|
| architecture | **Mixture of Experts** | **dense** |
| total / active params | 25.2B / **3.8B** | 30.7B / **30.7B** |
| layers | 30 | 60 |
| experts | **128 total, 8 active, 1 shared** | **none** |

**The MoE is literally your description.** 128 specialised expert blocks; a router picks 8 per
token, so each token is processed by a *subset chosen for that token*. "Best weights in
different places" is not a metaphor here — it is the routing table.

**The dense 31B is the opposite.** Every token passes through every parameter. There is no
selection. One layer processes everything.

## And the competition forces the compressed version

Three facts, all from our docs, and together they are the whole story:

1. The single allowed model is **`gemma-4-31b-it-qat-w4a16-ct`** — the **dense** 31B, not the MoE.
2. It is **QAT-quantized to W4A16, serialized as compressed-tensors**: 30.7B params in
   **23.27 GB** on disk, ~19.8 GB in VRAM. The BF16 checkpoint would be 59 GB.
3. **The MoE deliberately has no quantized checkpoint:** *"expert dim 704 is too small for
   4-bit."*

**So the design space the competition gives us is:**

```
MoE     128 experts, 8 active          -> FORBIDDEN (no W4A16 checkpoint, not an allowed model)
dense   31B, all params active         -> ALLOWED, but compressed to int4
```

It is not that the competition compressed the experts into one layer. **It gave us the model
that never had experts, and then compressed its precision.**

---

## The part that is actually actionable for us

Here is where your intuition becomes a mechanism the competition *does* allow:

**`max_loras = 8`.** The serving config declares `enable_lora=True`, `max_loras=8`,
`max_lora_rank=128`, and — critically — *"different agents in your hierarchy can use different
fine-tuned LoRA adapters"*, referenced as `adapter: <name>` on any `LlmAgent`.

**Eight adapters is eight specialised dimensions.** Not in the weights, in the adapters:

```yaml
locate_agent:  adapter: locate_lora    # retrieval / symbol-picking behaviour
apply_agent:   adapter: edit_lora      # the 12-line-fix behaviour
verify_agent:  adapter: verify_lora    # terse, mechanical
```

**That is your idea, expressed in the only vocabulary this competition permits.** MoE is
forbidden; multi-LoRA is explicitly supported and is very likely what the top of the leaderboard
is doing (forum 748051: *"the top of the leaderboard is dominated by those who trained LoRAs"*).

### The trap, from our own notes

vLLM issue **#50059**: high-rank, all-layer LoRA on a compressed-tensors int4 W4A16 base gives
**weak, non-reproducible** output. Rank 8-16 with partial layer coverage is deterministic;
rank-32 all-layer is not. So if we ever build this, **rank ≤ 16 and validate determinism**
before trusting a score.

---

## Open questions worth the deep research

1. **Does quantization destroy specialisation?** Is the W4A16 compressed-tensors conversion
   known to degrade some capabilities more than others? Search: *quantization degradation by
   task type*, *QAT vs post-training quantization on reasoning*.
2. **Is 30.7B dense at int4 actually worse than 25.2B MoE at bf16 for agentic coding?** The MoE
   runs 3.8B active params — cheaper per token — but needs all 25.2B resident. Neither stat is
   about quality; is there a published comparison?
3. **Can 8 LoRAs recover what a dense model flattens?** Search: *multi-LoRA routing*, *LoRA
   composition*, *adapter fusion vs mixture of adapters*, and Google's own *MoLE / MoRA* line
   of work.
4. **Superposition vs quantisation**: are these the same phenomenon? Both are "more information
   than the representation can hold cleanly". Search: *superposition sparse autoencoders*,
   *quantization as feature collapse*.
5. **The specific diagnosis for our benchmark**: our measured failure is that the model applies
   what the issue *states* (`markup=True` — resolved) and misses what it must *infer*
   (`hist[1:]` → `hist[:]` — failed). Is that a *capability* limit or a *routing* limit? An MoE
   with a "reason about existing code" expert might route to it; a dense model must do
   everything in one pass.

## My recommendation for what to search first

Start with **question 3**. It is the only one that is both theoretically interesting and
immediately buildable here — `max_loras=8` is in the serving config, the adapter format is
documented, and it is the one lever nobody on this leaderboard is likely to have exhausted.

The vocabulary that will get you to the right papers:

    mixture of experts · sparse activation · top-k routing · expert specialisation
    superposition · polysemanticity · sparse autoencoder
    task arithmetic · TIES merging · DARE · LoRA soup · adapter fusion
    multi-LoRA serving · adapter routing · MoLE · MoRA
    quantization-aware training · W4A16 · compressed-tensors · feature collapse
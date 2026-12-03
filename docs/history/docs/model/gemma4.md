# Gemma 4 Model Family & the Pinned Competition Base Model

**Scope:** external-web research on Google DeepMind's Gemma 4 family and on `google/gemma-4-31B-it-qat-w4a16-ct`, the single base model allowed by Kaggle competition *Google - The Gemma 4 Developer Agent Competition* (slug `gemma-4-developer-agent`). Research date **2026-10-12**. All facts are sourced; uncertain items are flagged `[UNVERIFIED]` or `[INFERRED]`.

**TL;DR for the competition**
- Base model is **Gemma 4 31B dense, instruction-tuned, QAT-quantized to W4A16, serialized as compressed-tensors**: 30.7B params, 60 layers, native 256K context, text+image (no audio).
- On-disk checkpoint is **23.27 GB** (`model.safetensors`); vLLM's in-VRAM packed footprint is documented as **~19.8 GB** (66% smaller than the 59 GB BF16 checkpoint). It fits a 24 GB L4 only barely; **TP=2 or TP=4 on the 4×L4 (96 GB) notebook is the sane configuration**.
- **Only the dense 31B has a W4A16 compressed-tensors checkpoint.** The 26B-A4B MoE deliberately has none (expert dim 704 is too small for 4-bit).
- **Train LoRA/QLoRA, never full fine-tuning** on 96 GB. Direct QLoRA on the packed W4A16 checkpoint is supported by Unsloth only from PR #11537 (merged **2026-09-28**); before that, PEFT could not read `weight_packed`.
- **Biggest known trap:** vLLM issue #50059 — high-rank, all-layer LoRA adapters on a compressed-tensors int4 W4A16 base produce **weak, non-reproducible** outputs; rank-8 partial-coverage adapters are fine. LoRA × compressed-tensors is *not* in vLLM's documented LoRA/quant support matrix. Prefer low rank (≤16) and validate determinism.
- No internet at scoring time ⇒ hosted Gemma (AI Studio / NIM / OpenRouter) is usable only for development, teacher data, or prompt iteration.

---

## 1. Release facts and licensing

| Fact | Value | Source |
|---|---|---|
| Gemma 4 announcement | **2026-04-02** (blog `datePublished` 2026-04-02T16:00Z) | [Google blog: "Gemma 4: Byte for byte, the most capable open models"](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) |
| Authors | Clément Farabet (VP Research, Google DeepMind), Olivier Lacombe (Director PM) | same |
| Initial sizes | E2B, E4B, 26B A4B (MoE), 31B (dense) | same |
| 12B "Unified" | added later — QAT blog (2026-06-05) says "just a couple of days ago, we released a 12B model" ⇒ ~2026-06-03 `[INFERRED]` | [QAT blog](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/) |
| Multi-Token Prediction (MTP) release | separate blog *(date not confirmed)* | [MTP blog link referenced by QAT post](https://blog.google/innovation-and-ai/technology/developers-tools/multi-token-prediction-gemma-4/) |
| QAT checkpoints release | **2026-06-05** | [QAT blog](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/) |
| Technical report | **arXiv:2607.02770**, v1 2026-07-02, v2 2026-07-24, 17 pages | [arXiv abs](https://arxiv.org/abs/2607.02770) |
| License | **Apache 2.0** (commercial use; a deliberate break from the older Gemma Terms) | [model card](https://huggingface.co/google/gemma-4-31B-it), [blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) |
| Prior ecosystem traction | 400M+ Gemma downloads, 100k+ community variants | [blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) |
| Positioning | 31B = #3 open model on Arena AI text leaderboard (as of 2026-04-01); 26B A4B = #6 | [blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) |
| Data cutoff | January 2025 | [model card](https://huggingface.co/google/gemma-4-31B-it) |
| HF collection | `google/gemma-4` | [collection](https://huggingface.co/collections/google/gemma-4) |

## 2. Model family: sizes, modalities, architecture

Five sizes. Source for the tables below: the official model cards ([31B](https://huggingface.co/google/gemma-4-31B-it), [26B A4B](https://huggingface.co/google/gemma-4-26B-A4B-it)) and the [Gemma 4 technical report](https://arxiv.org/abs/2607.02770).

### Dense

| | E2B | E4B | 12B Unified | **31B Dense** |
|---|---|---|---|---|
| Total params | 2.3B effective (5.1B w/ embeddings) | 4.5B effective (8B w/ embeddings) | 11.95B | **30.7B** |
| Layers | 35 | 42 | 48 | **60** |
| Sliding window | 512 | 512 | 1024 | **1024** |
| Context | 128K | 128K | 256K | **256K** |
| Vocab | 262K | 262K | 262K | **262K** |
| Modalities | text, image, audio | text, image, audio | text, image, audio | **text, image** |
| Vision encoder | ~150M | ~150M | none (encoder-free) | **~550M** |
| Audio encoder | ~300M | ~300M | none | **none** |

### MoE

| | 26B A4B |
|---|---|
| Total / active params | 25.2B / 3.8B |
| Layers | 30 |
| Sliding window | 1024 |
| Context | 256K |
| Experts | 128 total, 8 active, 1 shared |
| Modalities | text, image |
| Vision encoder | ~550M |

**Architectural notes**
- "E" = *effective* parameters: Per-Layer Embeddings (PLE) add large lookup tables so the active footprint is small ([model card](https://huggingface.co/google/gemma-4-31B-it)).
- "A" = *active* parameters (MoE); the 26B runs at roughly 4B-active decode speed but **all 25.2B weights must be resident** ([Google memory guide](https://ai.google.dev/gemma/docs/core)).
- **Hybrid attention:** local sliding-window attention interleaves with full global attention; the final layer is always global. Global layers use **unified Keys and Values** (`attention_k_eq_v`) and **Proportional RoPE (p-RoPE)** to hold long-context memory down ([model card](https://huggingface.co/google/gemma-4-31B-it)).
- **Native `system` role**, configurable **thinking mode**, **native function calling / structured output** ([blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/)).
- 140+ pre-training languages, "35+ out of the box"; 256K context on 12B/26B/31B, 128K on E2B/E4B.

### 31B architecture, read directly from the pinned checkpoint's `config.json`

Fetched from [google/gemma-4-31B-it-qat-w4a16-ct/config.json](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct/raw/main/config.json):

- `model_type = gemma4`, `architectures = ["Gemma4ForConditionalGeneration"]`
- `hidden_size = 5376`, `intermediate_size = 21504`, `hidden_act = gelu_pytorch_tanh`
- `num_hidden_layers = 60`; `layer_types` = **50 sliding + 10 full** (pattern: 5 sliding : 1 full)
- `num_attention_heads = 32`; `head_dim = 256` (sliding), `global_head_dim = 512` (full)
- `num_key_value_heads = 16`, `num_global_key_value_heads = 4`, `attention_k_eq_v = true`
- `sliding_window = 1024`; `max_position_embeddings = 262144`; `vocab_size = 262144`
- RoPE: global = proportional, `partial_rotary_factor = 0.25`, `rope_theta = 1e6`; sliding = default, `rope_theta = 1e4`
- `tie_word_embeddings = true`; `num_kv_shared_layers = 0` (the E2B/E4B KV-sharing caveat does **not** apply to 31B)
- Vision tower: `hidden_size = 1152`, `head_dim = 72`, default output length 280 tokens/image; vision soft-token budgets 70/140/280/560/1120

## 3. Benchmarks (instruction-tuned models)

From the official model card ([31B](https://huggingface.co/google/gemma-4-31B-it)) and reproduced by [NVIDIA NIM reference](https://docs.api.nvidia.com/nim/reference/google-gemma-4-31b-it):

| | **Gemma 4 31B** | 26B A4B | 12B Unified | E4B | E2B | Gemma 3 27B (no think) |
|---|---|---|---|---|---|---|
| MMLU Pro | **85.2%** | 82.6% | 77.2% | 69.4% | 60.0% | 67.6% |
| AIME 2026 (no tools) | **89.2%** | 88.3% | 77.5% | 42.5% | 37.5% | 20.8% |
| LiveCodeBench v6 | **80.0%** | 77.1% | 72.0% | 52.0% | 44.0% | 29.1% |
| Codeforces ELO | **2150** | 1718 | 1659 | 940 | 633 | 110 |
| GPQA Diamond | **84.3%** | 82.3% | 78.8% | 58.6% | 43.4% | 42.4% |
| **Tau2** (avg of 3) | **76.9%** | 68.2% | 69.0% | 42.2% | 24.5% | 16.2% |
| HLE (no tools / w/ search) | **19.5% / 26.5%** | 8.7% / 17.2% | 5.2% / – | – | – | – |
| BigBench Extra Hard | **74.4%** | 64.8% | 53.0% | 33.1% | 21.9% | 19.3% |
| MMMLU | **88.4%** | 86.3% | 83.4% | 76.6% | 67.4% | 70.7% |
| MMMU Pro (vision) | **76.9%** | 73.8% | 69.1% | 52.6% | 44.2% | 49.7% |
| MATH-Vision | **85.6%** | 82.4% | 79.7% | 59.5% | 52.4% | 46.0% |
| **MRCR v2 8-needle @128k** | **66.4%** | 44.1% | 43.4% | 25.4% | 19.1% | 13.5% |

**Read for an SWE agent:** LiveCodeBench v6 80.0 and Codeforces ELO 2150 put the 31B at roughly frontier-lite coding level; **Tau2 = 76.9%** is the agentic/tool-use headline; **MRCR v2 @128k = 66.4%** means long-context repo retrieval degrades noticeably well before the 256K ceiling — plan the agent around ~32–64K working contexts, not 256K.

## 4. The pinned base model: `gemma-4-31b-it-qat-w4a16-ct`

### 4.1 Name decoded

`gemma-4` · `31B` · `it` = instruction-tuned · `qat` = Quantization-Aware Training · `w4a16` = **4-bit integer weights, 16-bit activations** · `ct` = **compressed-tensors** (the HF serialization standard used by vLLM/SGLang).

Google's own routing table confirms `ct` = Compressed Tensors: *"**vLLM / SGLang** — SERVER: `{model-name}-qat-w4a16-ct`; MOBILE: `{model-name}-qat-mobile-ct` — High-throughput inference utilizing 4-bit weights with 16-bit activations."* ([ai.google.dev/gemma/docs/core](https://ai.google.dev/gemma/docs/core)). The other suffixes are `-qat-q4_0-gguf` (llama.cpp), `-qat-q4_0-unquantized` (re-conversion / MTP target), `-qat-q4_0-unquantized-assistant` (MTP drafter), `-qat-mobile-transformers` (edge).

The HF card lists the parent as `google/gemma-4-31B-it-qat-q4_0-unquantized` ([model card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct)).

### 4.2 Exact quantization recipe (from the shipped `config.json`)

```json
"quantization_config": {
  "format": "pack-quantized",
  "config_groups": { "group_0": {
      "targets": ["Linear"],
      "input_activations": null, "output_activations": null,
      "weights": { "type": "int", "num_bits": 4, "strategy": "group",
                   "group_size": 32, "symmetric": true, "dynamic": false,
                   "observer": "memoryless_minmax" } } },
  "ignore": [ /* 192 entries */ ]
}
```

- **What is quantized:** all text-decoder `Linear` layers (q/k/v/o, gate/up/down) → int4, symmetric, **group size 32**.
- **What is *not* quantized** (`ignore`, 192 entries): the entire **vision tower** (190 linears), `lm_head`, and `model.embed_vision.embedding_projection`. Embeddings are tied and stay BF16.
- **A16 is literal:** `input_activations`/`output_activations` are `null` ⇒ activations run in BF16.
- So the checkpoint is *mixed*: ~int4/BF16-scale text linears + BF16 embeddings + BF16 vision tower. This is why the repo is bigger than a naive 30.7B×0.5 B ≈ 15.4 GB.

### 4.3 Footprint (primary measurements)

| Item | Value | Source |
|---|---|---|
| `model.safetensors` | **23.27 GB** (single file) | [HF API blobs](https://huggingface.co/api/models/google/gemma-4-31B-it-qat-w4a16-ct?blobs=true) |
| Whole repo | **23.30 GB** | same |
| BF16 `google/gemma-4-31B-it` for comparison | **62.58 GB** (2 shards) | [HF API](https://huggingface.co/api/models/google/gemma-4-31B-it?blobs=true) |
| vLLM-documented w4a16 31B footprint | **19.8 GB** (from 59.0 GB BF16, ~66% saving) | [vLLM Gemma 4 usage guide](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html) |
| Google's Q4_0 (GGUF) guidance | 17.5 GB (+20% overhead advice) | [ai.google.dev/gemma/docs/core](https://ai.google.dev/gemma/docs/core) |
| Community confirmation | "official Google QAT TP=4 target … **23.3 GB, vision preserved**" | [noonghunna/club-3090 gemma-4-31b README](https://github.com/noonghunna/club-3090/blob/master/models/gemma-4-31b/README.md) |
| Repo created / downloads (2026-10-12) | 2026-06-04 / 317,365 | HF API |

> Note the spread: **23.3 GB on disk** (BF16 vision tower + BF16 embeddings + BF16 group-32 scales) vs **19.8 GB in vLLM VRAM**. Budget with the on-disk number for download/disk, and the ~19.8 GB number for VRAM.

### 4.4 Kernels and hardware support

- **vLLM:** supported; *"No `--quantization` flag is needed — vLLM auto-detects the quantization config from the checkpoint"* ([vLLM recipe](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html)). `pack-quantized` int4 weight-only is served through vLLM's WNA16/int4 kernel family (Marlin-class). Checkpoints: E2B, E4B, 12B, 31B.
- **SGLang:** supported (Gemma 4 cookbook, `gemma4` reasoning + tool parsers) ([SGLang cookbook](https://docs.sglang.io/cookbook/autoregressive/Google/Gemma4)). **Known SM121 bug:** *"[Bug] Gemma-4-31B QAT W4A16 CT fails gptq_marlin_repack on SM121"* ([sglang#28018](https://github.com/sgl-project/sglang/issues/28018)) — Blackwell-consumer specific; not a 31B-w4a16-ct problem on Ada/Hopper in principle, but it shows the W4A16 support surface is young.
- **Transformers:** loads via `CompressedTensorsConfig`; with `dequantize=True` weights become BF16 at load, with `use_optimized_inference=True` only FP8 gets a kernel — W4A16 falls back to dequantize-on-first-forward ([HF transformers compressed-tensors docs](https://github.com/huggingface/transformers/blob/main/docs/source/en/quantization/compressed_tensors.md)).
- **llama.cpp / Ollama / LM Studio:** use the **Q4_0 GGUF** checkpoint, *not* w4a16-ct. Google ships `-qat-q4_0-gguf` and `-qat-q4_0-unquantized` for conversion ([ai.google.dev/gemma/docs/core](https://ai.google.dev/gemma/docs/core)).
- **bitsandbytes / torchao:** do **not** natively read compressed-tensors `pack-quantized` checkpoints. bnb/torchao 4-bit paths are separate (they dequantize or requantize; see §5).
- **Hardware matrix:** NVIDIA Ampere/Hopper/Blackwell, AMD MI300X/MI325X/MI350X/MI355X (ROCm), and Google TPU via vLLM-TPU are all listed for Gemma 4 31B ([vLLM recipe](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html), [vLLM Gemma4 guide](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html)). NVIDIA NIM's reference page lists **A100 / H100 / H200 / B100 / B200 / GB200 — no L4** ([NIM reference](https://docs.api.nvidia.com/nim/reference/google-gemma-4-31b-it)).
- **L4 (Ada, sm89):** `[PARTIALLY VERIFIED]` No first-party kernel-support row was found for W4A16 on SM89. Positive evidence: the transformers compressed-tensors doc explicitly lists **SM89+ (Ada L4/L40)** for its FP8 path, and community reports run this exact checkpoint on a **single L4** ([dev.to Cloud Run case study](https://dev.to/gde/lessons-learned-deployment-trade-offs-with-gemma4-l4-cloud-run-and-antigravity-cli-lnl)) and on 2×/4× RTX 3090 (sm86) ([club-3090](https://github.com/noonghunna/club-3090/blob/master/models/gemma-4-31b/README.md)). Treat "runs on L4" as empirically true but not contractually guaranteed; **smoke-test the server before building on it**.
- **T4 (sm75) / P100 (sm60):** cannot use bf16 and cannot run the W4A16 int4 kernels; treat Kaggle T4×2/P100 as *inference-incompatible* with the pinned checkpoint and unsuitable for 31B LoRA. Only L4×4 (sm89, bf16-capable) is a realistic target.

### 4.5 Quality loss vs BF16

- Google: QAT *"preserves similar quality to bfloat16 while dramatically reducing memory"*; *"QAT results yield even higher overall quality compared to standard PTQ baselines"* ([QAT card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct), [QAT blog](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/)).
- Independent GGUF-side measurement: naive conversion of the QAT lattice to llama.cpp Q4_0 **loses a lot** (31B: 87.91% top-1 vs **96.67%** for Unsloth's `UD-Q4_K_XL`; 26B-A4B: 70.20% vs 85.63%) — i.e. **the container matters as much as the bits** ([Unsloth QAT analysis](https://unsloth.ai/docs/models/gemma-4/qat)). This is a GGUF-conversion caveat, not a statement about the vLLM w4a16-ct path.
- NVIDIA NIM publishes the BF16 benchmark table unchanged for the served model ([NIM reference](https://docs.api.nvidia.com/nim/reference/google-gemma-4-31b-it)).

## 5. Fine-tuning the pinned model offline (PEFT LoRA on QAT W4A16)

Google's own QAT post says: *"Fine-tune weights directly using Hugging Face Transformers and Unsloth"* ([QAT blog](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/)). In practice there are **three routes**, with different pitfalls.

### Route A — QLoRA directly on the packed W4A16 checkpoint (preferred if the toolchain is current)
- **Unsloth PR #11537, merged 2026-09-28** (2 weeks before this research): *"Load compressed-tensors packed INT4 checkpoints for QLoRA without a 16-bit copy (exact packed INT4 by default, NF4 fallback)"*. It adds `Int4PackedLinear` holding the checkpoint's own `weight_packed`/`weight_scale`/`weight_zero_point`/`weight_g_idx`, decoded by a Triton kernel **bit-exact to compressed-tensors**, so *"the LoRA trains on the weights that were evaluated and published"* ([unsloth#11537](https://github.com/unslothai/unsloth/pull/11537)).
- Fallback: `UNSLOTH_COMPRESSED_TENSORS_INT4=nf4` (or ROCm/CPU/no-Triton) decompresses-and-requantizes to bitsandbytes NF4. That **costs accuracy**: measured +1.6% / +4.4% / +4.5% wikitext-2 perplexity on three W4A16 test checkpoints, with 83–88% top-1 agreement with the exact weights (same PR).
- Before this PR, Unsloth/HF kept the checkpoint packed and **PEFT could not attach** ("PEFT finds `weight_packed` and no `weight`"); HF `transformers` main instead ignores `load_in_4bit` for these checkpoints and **decompresses the whole model to BF16 in memory at load** — trainable, but at 16-bit memory cost (example in the PR: Qwen3-8B w4a16 = 16.6 GB weights / 18.0 GB train peak BF16 vs 6.2 GB / 7.6 GB packed) (same PR).
- **Competition implication:** the *shipped* artifact is a PEFT adapter, so check your harness: an adapter trained via Unsloth's packed route must still be **attachable at inference to the w4a16-ct base**. Unsloth's packed `Int4PackedLinear` is an Unsloth-specific module; a plain PEFT/vLLM loader must be able to consume the saved adapter. Validate end-to-end before committing.

### Route B — train on the unquantized QAT sibling, then re-compress
- Train LoRA against `google/gemma-4-31B-it-qat-q4_0-unquantized` (BF16 weights extracted from the QAT pipeline; available for E2B/E4B/12B/26B-A4B/31B) ([ai.google.dev/gemma/docs/core](https://ai.google.dev/gemma/docs/core)), merge, then re-serialize to W4A16 with `llm-compressor`/`compressed-tensors`.
- **Public proof this works and is quality-neutral:** [`wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct`](https://huggingface.co/wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct) — an ARA-LoRA edit merged into the unquantized QAT checkpoint and re-compressed to int4 g32 `pack-quantized`, published as *"a load-compatible drop-in replacement for `google/gemma-4-31B-it-qat-w4a16-ct`"*. Their head-to-head vs the official W4A16 base: PIQA −0.71 pp, WinoGrande −0.16 pp, CommonsenseQA −0.16 pp (all within standard error), EQ-Bench **+4.05**. They document the exact `compress_to_w4a16.py` + `recipe.yaml` path.
- **Catch for this competition:** re-compression produces a *full base model*, and the submission format allows only **adapters + skills + prompts** — so Route B is useful for *validating* that a trained adapter survives quantization, but you probably cannot ship the merged/recompressed weights.

### Route C — generic QLoRA on the BF16 base, ship the adapter
- Standard `prepare_model_for_kbit_training` + bnb NF4 + LoRA on `google/gemma-4-31B-it` (or the unquantized QAT sibling), ship the PEFT adapter, hope the harness applies it to the w4a16-ct base ([PEFT quantization guide](https://github.com/huggingface/peft/blob/main/docs/source/developer_guides/quantization.md)).
- This is the most portable adapter format, but it is **not** the same quantization lattice the adapter will be loaded onto — expect a small distribution shift. This is the main unsolved risk of the whole competition and it is a *harness* question, not a model-card question.

### Known pitfalls and constraints

| Pitfall | Detail | Source |
|---|---|---|
| **vLLM LoRA × compressed-tensors int4 is buggy at high rank** | rank-32 all-layer adapters on a W4A16 g32 base give **weak, non-reproducible** outputs (differ across restarts at temp 0); rank-8 last-8-layer adapters are deterministic; slicing to rank 16 is reproducible again. Reproduced on vLLM 0.17.1 **and** 0.24.0 (RTX 5090). LoRA × compressed-tensors is **absent from vLLM's documented LoRA/quant support matrix** (QLoRA/GPTQ/AWQ only) | [vllm#50059](https://github.com/vllm-project/vllm/issues/50059) |
| vLLM LoRA support for int4 compressed-tensors is recent | PR #28791 "Add INT4 compressed-tensors + LoRA support (including MoE)"; PR #31453 fixed `select_gemm_impl` for LoRA on `CompressedTensorsWNA16MoEMethod` | [vllm#28791](https://github.com/vllm-project/vllm/pull/28791), [PR #31453](https://app.semanticdiff.com/gh/vllm-project/vllm/pull/31453/overview) |
| PEFT cannot read `weight_packed` | plain `get_peft_model` on a packed W4A16 checkpoint fails/rejects; needs the Unsloth packed loader or `dequantize=True` | [unsloth#11537](https://github.com/unslothai/unsloth/pull/11537) |
| FlashAttention rejects global-layer `head_dim=512` | FA2 supports ≤256; Gemma 4 31B mixes head_dim 256 (sliding) and 512 (global). Use `attn_implementation="sdpa"` (or Unsloth's kernels) | [unsloth#5154](https://github.com/unslothai/unsloth/issues/5154) |
| KV-sharing cache bug | `num_kv_shared_layers=0` hits `layer_types[:-0] == []` → IndexError on 31B/26B-A4B inference in some versions; E2B/E4B have a separate `use_cache=False` corruption bug | [Unsloth Gemma 4 train guide](https://unsloth.ai/docs/models/gemma-4/train) |
| Gradient-norm spikes | "Gemma 4 31B grad_norm spikes to ~11,000 on a normal-looking step during LoRA fine-tuning" | [unsloth#5207](https://github.com/unslothai/unsloth/issues/5207) |
| HF/Unsloth stack drift | 31B QLoRA on a 32 GB Blackwell needed torch 2.11+cu129, transformers ≥5.5.3, trl 0.23 `SFTConfig`, sdpa; the pypi Unsloth build OOM'd at seq 512/r=8 until the Studio kernel build | [unsloth#5154](https://github.com/unslothai/unsloth/issues/5154) |
| Multimodal loss quirk | E2B/E4B train with loss 13–15 (normal for multimodal); 26B/31B start at 1–3 (text) / 3–5 (vision) | [Unsloth train guide](https://unsloth.ai/docs/models/gemma-4/train) |
| Thinking template | use `gemma-4-thinking` chat template for 26B/31B; keep ≥75% reasoning examples if you want to preserve reasoning ability | same |

### Training memory reality check (for the 12 h / 96 GB budget)

- **Unsloth:** `31B QLoRA works with 22GB` VRAM; 26B-A4B LoRA needs >40 GB; Unsloth claims ~1.5× faster and ~60% less VRAM than FA2 setups ([Unsloth train guide](https://unsloth.ai/docs/models/gemma-4/train)).
- Community 31B QLoRA config that worked on 32 GB Blackwell: **LoRA r=8, alpha=16, seq_length=512, sdpa**, ≈22 GB peak ([unsloth#5154](https://github.com/unslothai/unsloth/issues/5154)).
- **Full fine-tuning of 31B is out of reach on 96 GB** (≈62 GB BF16 weights + grads + Adam states ≥ 16 bytes/param). LoRA/QLoRA is the only practical route; the competition's "optional PEFT LoRA adapters" slot effectively mandates it.
- Sequence length is the main memory lever besides rank: long-context SFT at 8K+ needs gradient checkpointing, which historically forced `use_cache=False` (see KV-sharing bug). Plan for 1K–4K training sequences.
- **12 h wall clock:** model weights alone are 23 GB and a cold load on a single L4 was measured at **~5.5–6.5 minutes** ([dev.to](https://dev.to/gde/lessons-learned-deployment-trade-offs-with-gemma4-l4-cloud-run-and-antigravity-cli-lnl)); that is inside the harness budget but leaves no room for multi-hour training runs inside the scoring window. Training must happen *before* submission.

## 6. Hosted and alternative access

| Channel | Details | Source |
|---|---|---|
| Hugging Face (official) | [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) (62.6 GB, ~9.6M downloads), [`google/gemma-4-31B-it-qat-w4a16-ct`](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct), [`google/gemma-4-26B-A4B-it`](https://huggingface.co/google/gemma-4-26B-A4B-it), [collection](https://huggingface.co/collections/google/gemma-4) | HF |
| QAT collections | [gemma-4-qat-q4-0](https://huggingface.co/collections/google/gemma-4-qat-q4-0), [gemma-4-qat-mobile](https://huggingface.co/collections/google/gemma-4-qat-mobile) | HF |
| Kaggle Models | [kaggle.com/models/google/gemma-4](https://www.kaggle.com/models/google/gemma-4/transformers) — official QAT checkpoints are also on Kaggle (relevant: the competition pins the Kaggle copy) | [Google docs](https://ai.google.dev/gemma/docs/core) |
| Google AI Studio | `model=gemma-4-31b-it` (31B and 26B MoE) linked from the launch post | [launch blog](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) |
| Gemini API | **Not documented.** The Gemini API model list as of 2026-10-12 contains no Gemma entries | [Gemini API models](https://ai.google.dev/gemini-api/docs/models) |
| Third-party claim: "Gemini API free daily access to Gemma 4 26B and 31B, 3,000 calls/day" | `[UNVERIFIED]` — not found in Google's docs; do not rely on it, and it is moot offline at scoring time | [kocpc article](https://en.kocpc.com.tw/archives/3753) |
| NVIDIA NIM | [`google/gemma-4-31b-it`](https://build.nvidia.com/google/gemma-4-31b-it); reference page lists runtimes vLLM + SGLang, hardware A100/H100/H200/B100/B200/GB200 (no L4), build.nvidia.com from 2026-04-02 | [NIM reference](https://docs.api.nvidia.com/nim/reference/google-gemma-4-31b-it) |
| vLLM | First-class recipe; MTP assistant models; nightly needed for MTP | [vLLM recipe](https://recipes.vllm.ai/Google/gemma-4-31B-it), [usage guide](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html) |
| SGLang | Cookbook page with `gemma4` reasoning + tool parsers; B200 needs `--attention-backend triton` for vision | [SGLang cookbook](https://docs.sglang.io/cookbook/autoregressive/Google/Gemma4) |
| Local runtimes | llama.cpp / Ollama / LM Studio / MLX / LiteRT-LM / Transformers.js (all via the QAT Q4_0 / mobile collections) | [QAT blog](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/) |
| Hosted third parties | OpenRouter (`google/gemma-4-31b-it:free`), Vercel AI Gateway, DeepInfra, Fireworks, SiliconFlow, Replicate, Vast.ai, Sakura AI Engine | e.g. [OpenRouter](https://openrouter.ai/google/gemma-4-31b-it:free), [Vercel AI Gateway](https://vercel-docs.vercel.sh/ai-gateway/models/gemma-4-31b-it) |
| Community quants | `RedHatAI/gemma-4-31B-it-FP8-dynamic` (Hopper/Blackwell), `nvidia/gemma-4-31B-it-NVFP4` (Blackwell), `cyankiwi/gemma-4-31B-it-qat-AWQ-INT4`, Unsloth GGUFs (`UD-Q4_K_XL`), MLX | [vLLM recipe](https://recipes.vllm.ai/Google/gemma-4-31B-it) |

## 7. Practical numbers: 31B at 4-bit

### 7.1 Memory planning on 4×L4 (96 GB)

- Weights: **~19.8 GB** effective VRAM (vLLM); **23.3 GB** on disk.
- **KV cache — compute it explicitly.** Only the **10 global layers** keep unbounded KV; the 50 sliding layers are capped at the 1024-token window. With `num_global_key_value_heads = 4`, `global_head_dim = 512`, and unified K/V:
  - global KV = 10 × 4 × 512 × 2 B = **40 KB/token BF16** (20 KB/token with FP8 KV)
  - ⇒ **1.34 GB @32K · 5.37 GB @128K · 10.74 GB @256K** (BF16); halve for `--kv-cache-dtype fp8`
  - sliding layers add a fixed **~0.4 GB** regardless of context.
- **Configurations that should work:**
  - **TP=2** (2×24 GB = 48 GB): 23.3/2 ≈ 11.7 GB weights per GPU + ~12 GB per GPU left for activations/KV ⇒ comfortable to ~64K FP8 context. This is the default recommendation.
  - **TP=4** (96 GB): ~5.8 GB weights/GPU; community runs 262K context this way (club-3090's official-QAT TP=4 profile, "257K recall-verified"). Note L4s are PCIe-connected (no NVLink), so TP=4 pays more communication overhead than the 3090/NVLink setups that report those numbers.
  - **TP=1 (single L4, 24 GB):** *tight.* [club-3090](https://github.com/noonghunna/club-3090/blob/master/models/gemma-4-31b/README.md) warns "single-card boot OOMs on 24 GB Ampere regardless of KV format"; the [dev.to L4 study](https://dev.to/gde/lessons-learned-deployment-trade-offs-with-gemma4-l4-cloud-run-and-antigravity-cli-lnl) did run a single L4 with `--max-model-len 4096 --kv-cache-dtype fp8 --gpu-memory-utilization 0.95`, and used `--cpu-offload-gb 14` for a higher-concurrency profile (with an explicit warning that CPU offload drops throughput to ~1–5 tok/s).
- **Levers:** `--gpu-memory-utilization 0.90–0.95`, `--kv-cache-dtype fp8` (≈50% KV saving), `--max-model-len` sized to the real workload, `--limit-mm-per-prompt '{"image": 0}' (31B has no audio)`, `--async-scheduling`, prefix caching for the repo-fix loop.

### 7.2 Throughput (measured, with hardware caveats)

| Setup | Result | Source |
|---|---|---|
| 2× RTX 3090, BF16, TP=2 | **~59 decode tok/s**, 224K ctx | [club-3090](https://github.com/noonghunna/club-3090/blob/master/models/gemma-4-31b/README.md) |
| 4× RTX 3090, **official Google QAT w4a16-ct** + MTP n=2, TP=4 | **80.6 tok/s (narrative) / 92.3 tok/s (code)**, 262K ctx | same |
| DGX Spark (GB10), NVFP4, conc 32 | 182.8 prefill / **167.0 decode tok/s aggregate**, ~5.7 tok/s/stream, TTFT median 531 ms, NVFP4 weights ≈17 GB | [autobench](https://gauravmm.github.io/autobench/configs/gemma-4-31b-it-vllm-nvfp4/) |
| Single L4, w4a16-ct, 4K ctx, fp8 KV | "Very fast" relative to offload, ≤32 concurrent users | [dev.to](https://dev.to/gde/lessons-learned-deployment-trade-offs-with-gemma4-l4-cloud-run-and-antigravity-cli-lnl) |
| **L4 absolute numbers** | `[UNVERIFIED]` — no published tok/s benchmark found for 31B w4a16 on L4 | — |

**Estimate `[INFERRED]`:** an L4 has ~300 GB/s HBM and ~30 TFLOPS BF16 vs RTX 3090's ~936 GB/s and ~71 TFLOPS. Memory-bound 4-bit decode scales with bandwidth, so a 2×L4 TP=2 setup should land materially below the 3090 numbers — expect roughly **15–35 tok/s aggregate decode** at low concurrency. For a 120-task SWE sweep, agent latency will be **token-bound**: budget accordingly and use MTP (assistant 0.5B/927 MB, `num_speculative_tokens` 4–8, needs vLLM nightly) if you can.

### 7.3 Context, tool calling, thinking

- **Native max context:** 262,144 positions. **Usable:** MRCR v2 8-needle @128k = 66.4% (31B, best in family). The DGX Spark write-up describes a llama.cpp "global-attention KV cliff" (88 GB resident, decode crawling) that vLLM's paged KV + NVFP4 fixed ([autobench](https://gauravmm.github.io/autobench/configs/gemma-4-31b-it-vllm-nvfp4/)) — i.e. **engine choice dominates long-context viability**. Recommended working window for an agent: 32–64K, not 256K.
- **Function calling:** native, with dedicated special tokens and a custom tool-use protocol ([vLLM recipe](https://recipes.vllm.ai/Google/gemma-4-31B-it)). vLLM: `--enable-auto-tool-choice --tool-call-parser gemma4 --reasoning-parser gemma4 --chat-template examples/tool_chat_template_gemma4.jinja`. SGLang: `--tool-call-parser gemma4`.
- **Thinking mode:** put `<|think|>` at the start of the system prompt; output is `<|channel>thought\n…<channel|>`. With thinking disabled, 12B/26B/31B still emit an **empty** thought block. Keep prior-turn thoughts **out of history** except on tool-call turns. Sampling: `temperature=1.0, top_p=0.95, top_k=64` ([model card](https://huggingface.co/google/gemma-4-31B-it)).
- **Vision token budget:** 70/140/280 (default)/560/1120 per image. Irrelevant for text-only SWE; can be zeroed to save profiling memory.
- **Community tool-use datapoint:** BFCL v4 `89%` non-live function-calling for a 26B-A4B GGUF quant `[UNVERIFIED — single community report]` ([discussion](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/discussions/42)). Official Tau2 for 31B is 76.9%.

## 8. Direct implications for the competition

1. **Everything must attach to one frozen artifact.** The scoring harness loads `gemma-4-31b-it-qat-w4a16-ct`; submission is adapters + skills + prompts. There is no freedom to swap in a bf16, FP8, AWQ, or NVFP4 variant at scoring time.
2. **Ship a conservative LoRA.** Rank ≤16 (vLLM #50059), consider partial layer coverage, keep `target_modules` to the projections the packed checkpoint actually quantizes (q/k/v/o/gate/up/down), and **verify determinism** (same prompt, temp 0, twice) on the target engine before trusting the score.
3. **Train with either the packed-INT4 QLoRA path (Unsloth ≥ 2026-09-28) or on the `-qat-q4_0-unquantized` BF16 sibling** — and in both cases, prove the adapter loads onto the *shipped* w4a16-ct base in the *harness's* engine. This is the single highest-risk unknown.
4. **Budget the 12 h like an inference problem, not a training problem.** ~19.8 GB of weights, ~5–6 min cold load on one L4, and 120 tasks. Prefer TP=2 + FP8 KV + 32–64K context + MTP; keep the tool loop shallow.
5. **Do not plan on full fine-tuning, T4/P100, or 256K contexts.** LoRA/QLoRA only; L4 only; cap context.
6. **Offline at scoring:** no Gemini/NIM/OpenRouter calls. Any hosted use must be a *development-time* teacher (data generation, prompt search, reference patches).

## 9. Explicit uncertainties

- **Adapter ↔ quantized-base compatibility under the official harness** — not determinable from model documentation. Needs a harness-level test.
- **Whether LoRA × compressed-tensors W4A16 is officially supported by the scoring engine's vLLM version** — vLLM's own docs omit it from the LoRA/quant matrix, and #50059 shows a correctness bug at rank 32 (`[VERIFIED as an open report; support status unclear]`).
- **L4 decode throughput for 31B w4a16** — no primary benchmark found; my 15–35 tok/s figure is an inference from bandwidth ratios.
- **W4A16 int4 kernel support on SM89** — empirically demonstrated by community runs, not confirmed in a first-party support matrix.
- **"Gemini API free daily access" claim** — unverified; Google's own docs list no Gemma models in the Gemini API.
- **12B release date (~2026-06-03)** — inferred from "a couple of days ago" in the 2026-06-05 QAT post.
- **MTP blog date** — linked but not fetched in full.

## 10. Key sources (primary first)

- [Gemma 4 launch blog (2026-04-02)](https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/) · [via reader](https://r.jina.ai/https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/)
- [Gemma 4 QAT blog (2026-06-05)](https://blog.google/innovation-and-ai/technology/developers-tools/quantization-aware-training-gemma-4/)
- [Gemma 4 Technical Report, arXiv:2607.02770](https://arxiv.org/abs/2607.02770)
- [Gemma 4 model overview / QAT routing table (ai.google.dev)](https://ai.google.dev/gemma/docs/core)
- [google/gemma-4-31B-it model card](https://huggingface.co/google/gemma-4-31B-it) · [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it)
- [google/gemma-4-31B-it-qat-w4a16-ct model card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct) · [config.json](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct/raw/main/config.json) · [HF API blob sizes](https://huggingface.co/api/models/google/gemma-4-31B-it-qat-w4a16-ct?blobs=true)
- [vLLM Gemma 4 usage guide (QAT W4A16 section)](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html) · [vLLM recipe](https://recipes.vllm.ai/Google/gemma-4-31B-it)
- [SGLang Gemma 4 cookbook](https://docs.sglang.io/cookbook/autoregressive/Google/Gemma4) · [sglang#28018 SM121 marlin bug](https://github.com/sgl-project/sglang/issues/28018)
- [Unsloth Gemma 4 QAT guide](https://unsloth.ai/docs/models/gemma-4/qat) · [Unsloth Gemma 4 fine-tuning guide](https://unsloth.ai/docs/models/gemma-4/train) · [unsloth#11537 packed-INT4 QLoRA PR](https://github.com/unslothai/unsloth/pull/11537) · [unsloth#5154 31B QLoRA](https://github.com/unslothai/unsloth/issues/5154) · [unsloth#5207 grad-norm spikes](https://github.com/unslothai/unsloth/issues/5207)
- [vLLM #50059 LoRA on compressed-tensors int4](https://github.com/vllm-project/vllm/issues/50059) · [vllm#28791 INT4 compressed-tensors + LoRA](https://github.com/vllm-project/vllm/pull/28791)
- [HF transformers compressed-tensors docs](https://github.com/huggingface/transformers/blob/main/docs/source/en/quantization/compressed_tensors.md) · [PEFT quantization guide](https://github.com/huggingface/peft/blob/main/docs/source/developer_guides/quantization.md)
- [NVIDIA NIM reference: google/gemma-4-31b-it](https://docs.api.nvidia.com/nim/reference/google-gemma-4-31b-it) · [build.nvidia.com](https://build.nvidia.com/google/gemma-4-31b-it)
- [club-3090 Gemma 4 31B on 2×/4× RTX 3090](https://github.com/noonghunna/club-3090/blob/master/models/gemma-4-31b/README.md)
- [dev.to: Gemma4 + NVIDIA L4 deployment trade-offs](https://dev.to/gde/lessons-learned-deployment-trade-offs-with-gemma4-l4-cloud-run-and-antigravity-cli-lnl)
- [DGX Spark Autobench: Gemma 4 31B vLLM NVFP4](https://gauravmm.github.io/autobench/configs/gemma-4-31b-it-vllm-nvfp4/)
- [wnfldchen W4A16 re-compression reference](https://huggingface.co/wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct)

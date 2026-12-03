# Theme 2 — Code Graphs, Repository-Level Retrieval, and Localization
### Deep-dive extension of `priorart.md` §4 for *Google – The Gemma 4 Developer Agent Competition* (Kaggle 149921)

> **Scope and stance.** This document **extends** §4 of [priorart.md](priorart.md). It does not restate it. Where the literature disagrees with §4, it says so explicitly in a **CONTRADICTS §4** box. Every claim carries an arXiv ID or a URL; numbers I could not read off a primary source are flagged [UNCERTAIN].
>
> **Primary sources opened for this document** (full text, not just abstracts): LocAgent (ar5iv), CoSIL (arXiv HTML v3), RepoGraph (ar5iv), PyCG (ar5iv), Agentless (ar5iv), CodePlan, CodeR, GraphCoder, SWE-Fixer, KGCompass, LingmaAgent, OrcaLoca, CORE-Bench (arXiv HTML v3), SemNav, LARGER, FeatLens, CPyGraph, PyFlow, GRAPHIA, Lost-in-the-Middle (ar5iv), CrossCodeEval, RepoBench, CodeRankEmbed, SPLADE, code2vec, GraphCodeBERT, OctoLong, A²Agent, CodeScout, Beyond-Localization.

---

## 0. Six findings that should change what the parent does next

| # | Finding | Evidence | Consequence for the submission |
|---|---|---|---|
| **F1** | **Localization is *not* the binding constraint; repair-under-uncertainty is.** With *ground-truth* file+line spans injected, three SOTA repair systems on SWE-bench Lite reach only **40.3% / 43.0% / 39.0%** resolved, up from **28.0% / 29.3% / 32.7%**. Baseline file-hit is already 65–85%. | [arXiv 2603.29067](https://arxiv.org/abs/2603.29067) Tables 1–4 | Stop spending marginal effort on localization accuracy. Spend it on **patch diversity + selection** and on *how* localized context is consumed. |
| **F2** | **The shipped graph's single edge type is the wrong one for the questions that matter.** The strongest graph systems all add **import / contain / inherit** edges and a **directory→file→class→function containment tree**; calls-only loses module-boundary reasoning. | [LocAgent 2503.09089](https://arxiv.org/abs/2503.09089) §3.1; [LARGER 2605.16352](https://arxiv.org/abs/2605.16352) | Rebuild containment + import + inherit edges in ~200 LOC of pure `ast` code (§3.1). Highest ROI hour in Theme 2. |
| **F3** | **Lexical retrieval is the right *anchor*, not the fallback.** BM25 file-level Acc@1 = **38.69%**, best code embedding = **52.55%**; the 2026 consensus (LARGER, SemNav, citation-grounded comprehension) is **lexical seed → structural expansion**, not dense-only. | [LocAgent Table 4](https://arxiv.org/abs/2503.09089); [LARGER](https://arxiv.org/abs/2605.16352); [2512.12117](https://arxiv.org/abs/2512.12117) | Use BM25/substring as the **seed generator**, then expand over the (repaired) graph. Do not trust the shipped 256-d vectors as the primary ranker. |
| **F4** | **Graph expansion is worth double digits and is nearly free.** LARGER: **+13.9 pts** file Acc@5 tuned, **+11.8 pts** with *fixed, untuned* hyperparameters. Citation-grounded hybrid (BM25 + BGE + Neo4j import expansion): **+14–18 pts** over single-mode, finding cross-file evidence that pure text similarity misses in **62%** of architectural queries. | [2605.16352](https://arxiv.org/abs/2605.16352); [2512.12117](https://arxiv.org/abs/2512.12117) | The fixed-hyperparameter number is the one that matters here: **no tuning budget needed at eval time.** |
| **F5** | **A common prior is contradicted.** Retrieval performance **saturates long before retriever recall does**: top-20 → top-50 retrieved docs buys **~1.5% (GPT-3.5-Turbo)** and **~1% (Claude-1.3)**; and mid-context evidence can be *worse than no context at all*. | [Lost in the Middle 2307.03172](https://arxiv.org/abs/2307.03172) §2.3, §5 | More retrieved context is **not** monotonically good. Cap context; **order the prompt** (query first and last; decisive evidence at the edges). |
| **F6** | **A 4B model + a *language server* beats larger baselines at localization.** SemNav reports File Hit@10 **68.33% → 82.67%** with **Gemma 4B**, *and* a **48.2%** reduction in working-context load. | [SemNav 2609.31176](https://arxiv.org/abs/2609.31176) | The "repair" in this theme is real: on-demand symbol resolution (LSP/pyright/jedi) is a **published, measured** way to enrich a thin graph — and it shrinks context, which is the actual currency here. |

---

## 1. The core artifacts, verified from primary sources

### 1.1 RepoGraph (2410.14684) — what it actually builds, and what +32.8% means

[RepoGraph](https://arxiv.org/abs/2410.14684) (ICLR 2025) builds a **line-level** graph: every node is *one line of code* with `line_number` / `file_name` attributes; edges encode **definition→reference** and **containment / inheritance / invocation** dependencies. Retrieval extracts an **ego-graph** around keyword-matched central nodes and flattens it to text; the paper explicitly studies multiple sub-graph retrieval algorithms and integration strategies. Plugging it into **four** existing SWE-bench systems (both agent frameworks and procedural/agentless frameworks) gives an **average relative improvement of 32.8%** with **no retraining**.

*Correction to §4 of the prior doc:* §4 says "def nodes and ref nodes … edges encode containment, inheritance and invocation." The primary text says nodes are **lines**, and RepoGraph is *not* a symbol-level call graph — it is a line-level def/ref graph. That distinction matters for transfer: **RepoGraph's granularity is finer than the shipped graph's, but the shipped graph carries source text per node, which is strictly better for prompting.** The correct port is therefore not "copy RepoGraph" but "re-derive the fine-grained def/ref relation **inside each shipped node**" (see §3.1).

Cost is real and is the main constraint: the ICLR text reports procedural plug-ins finishing in roughly 2–3 h and agent frameworks taking **up to ~10 h of inference per full benchmark run**. [UNCERTAIN] — I read the 32.8% and the "four systems" claim in the abstract and body via ar5iv, but the per-run wall-clock figures come from §4 of the prior doc and were **not** re-verified here.

### 1.2 LocAgent (2503.09089) — the canonical heterogeneous graph

[LocAgent](https://arxiv.org/abs/2503.09089) (ACL 2025) builds a **directed heterogeneous graph**:

* **Nodes**: `{directory, file, class, function}` — smallest granularity is the **function**, and *the function body is the retrieval document*.
* **Edges**: `{contain, import, invoke, inherit}` — **four** edge types, of which the shipped graph has exactly one (invoke ≈ calls).
* Indexing is **4-layer**, consulted top to bottom: (1) unique entity-ID index on fully-qualified name; (2) global name→nodes dictionary; (3) **BM25 inverted index over entity IDs**; (4) inverted index over code chunks for keywords matching neither name nor ID.
* Three unified tools: `SearchEntity(keywords)` → entities + snippets at three detail levels (`fold` / `preview` / `full`); `TraverseGraph(start_entity_ids, direction, traverse_hops, entity_types, relation_types)` → subgraph in an **expanded tree format**; `RetrieveEntity(entity_ids)` → full code.
* **Confidence = consistency**: reciprocal rank across multiple iterations, summed per entity.
* Fine-tuning: 433 successful Claude-3.5 trajectories + 335 self-generated successful Qwen2.5-32B trajectories → **LoRA** SFT of Qwen2.5-Coder-Instruct **7B and 32B**, then distilled to 7B.

**Headline (their Table 4, SWE-bench Lite, 274 instances after excluding patches with no modified existing function):**

| Family | Method | Loc model | File Acc@1 | File Acc@3 | File Acc@5 | Module Acc@5 | Module Acc@10 | Func Acc@5 | Func Acc@10 |
|---|---|---|---|---|---|---|---|---|---|
| Embedding | BM25 | – | 38.69 | 51.82 | 61.68 | 45.26 | 52.92 | 31.75 | 36.86 |
| Embedding | E5-base-v2 | – | 49.64 | 74.45 | 80.29 | 67.88 | 72.26 | 39.42 | 51.09 |
| Embedding | Jina-Code-v2 | – | 43.43 | 71.17 | 80.29 | 63.50 | 72.63 | 42.34 | 52.19 |
| Embedding | Codesage-large-v2 | – | 47.81 | 69.34 | 78.10 | 60.58 | 69.71 | 33.94 | 44.53 |
| Embedding | **CodeRankEmbed** | – | **52.55** | 77.74 | 84.67 | 71.90 | 78.83 | 51.82 | 58.76 |
| Procedure | Agentless | GPT-4o | 67.15 | 74.45 | 74.45 | 67.15 | 67.15 | 55.47 | 55.47 |
| Procedure | Agentless | Claude-3.5 | 72.63 | 79.20 | 79.56 | 68.98 | 68.98 | 58.76 | 58.76 |
| Agent | MoatlessTools | Claude-3.5 | 72.63 | 85.77 | 86.13 | 76.28 | 76.28 | 64.60 | 64.96 |
| Agent | SWE-agent | Claude-3.5 | 77.37 | 87.23 | 90.15 | 77.74 | 78.10 | 64.23 | 64.60 |
| Agent | OpenHands | Claude-3.5 | 76.28 | 89.78 | 90.15 | 83.21 | 83.58 | 68.25 | 70.07 |
| **Graph** | **LocAgent** | **Qwen2.5-7B(ft)** | 70.80 | 84.67 | 88.32 | 81.02 | 82.85 | 64.23 | 71.53 |
| **Graph** | **LocAgent** | **Qwen2.5-32B(ft)** | **75.91** | **90.51** | **92.70** | **85.77** | **87.23** | **71.90** | **77.01** |
| **Graph** | LocAgent | Claude-3.5 | 77.74 | 91.97 | 94.16 | 86.50 | 87.59 | 73.36 | 77.37 |

**Read this table carefully — it is the single most useful artifact in this document:**

1. **A 7B fine-tune on a code graph beats GPT-4o Agentless on every metric.** LocAgent-7B(ft) = 70.80 File Acc@1 vs Agentless-GPT-4o 67.15. Graph structure substitutes for model scale.
2. **The dense-vs-BM25 delta is +13.9 points at file Acc@1** (52.55 − 38.69) — but the *ceiling* for the best pure retriever is ~53%, versus ~71% for the worst *agent* and ~76% for a 32B graph agent.
3. Cost: ~86% reduction, **$0.66 → $0.09 per example** for the 32B fine-tune vs Claude-3.5. Offline with no API cost this is irrelevant *except* that it proves the fine-tune path works at **32B with LoRA** — directly relevant to the prior doc's open LoRA-sufficiency question (§3.5 there).
4. Their LoRA recipe uses **433 + 335 = 768 trajectories** to get a 32B to 75.91% File Acc@1. That is an order of magnitude smaller than the SWE-RL / R2E / Skywork scale, and it is a *localization-only* objective.

**CONTRADICTS §4 of priorart.md** (weakly): §4 cites LocAgent's "92.7% file-level localization" without noting that 92.7 is **Acc@5 with Claude-3.5**, not the open 32B fine-tune (75.91 Acc@1 / 92.70 Acc@5). Quoting 92.7 as the open-model number overstates it; the honest open-model numbers are **75.91 Acc@1 / 92.70 Acc@5** at 32B and **70.80 / 88.32** at 7B.

[UNCERTAIN] LocAgent's **ablation table** (contribution of TraverseGraph, the BM25 index layers, consistency voting) lives in §5.6, which I could not reach inside the returned HTML payload. One search snippet confirms a row of the form "Traverse Hops: 1 | 86.86 | 80.29 | 66.79" exists. **Do not cite LocAgent ablations without opening §5.6 directly.**

### 1.3 CoSIL (2503.22424) — the training-free graph searcher, and the empty-rate metric

[CoSIL](https://arxiv.org/abs/2503.22424) (v3, Oct 2025) is **function-level localization with no training and no index**. Two-phase graph search:

* **Phase 1 (breadth, file level)**: **dynamically constructed module call graph** — the graph is built **per query**, not persisted.
* **Phase 2 (depth, function level)**: expand the module call graph into a **function call graph** and search it **iteratively**.
* **Pruner**: an LLM boolean gate on each candidate node. If it returns False, expansion is rejected *and the node is excluded from context*. This is the mechanism that keeps the search direction controlled.
* **Reflective Alignment**: at the end of *each* phase, an **extra independent short-context query** reranks and **reformats** the output. It exists purely because the model cannot hold the output format in long contexts.
* Costs: **$0.02** on DeepSeek-v3-0324 and **$0.34** on GPT-4o-2024-0806 per issue.

**Headline:** Top-1 localization **43.3% (SWE-bench Lite)** and **44.6% (SWE-bench Verified)** with Qwen2.5-Coder-32B; **file-level +6.61%**, **function-level +96.04%** over prior methods on average; integrated into Agentless it lifts resolution by **2.98–30.5%**.

**Their Table II is the most directly comparable cross-system table in the literature** (SWE-bench Lite; **ER = empty rate**, the fraction of runs producing *no* usable output):

| Loc model | Method | File Top-1 | File MAP | Func Top-1 | Func MAP | **ER** |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder-7B | Agentless-FL | 0.333 | 0.437 | 0.173 | 0.218 | 5.33% |
| Qwen2.5-Coder-7B | OrcaLoca | 0.467 | 0.478 | 0.157 | 0.209 | 8.33% |
| Qwen2.5-Coder-7B | LocAgent | 0.400 | 0.458 | 0.047 | 0.091 | **21.00%** |
| Qwen2.5-Coder-7B | **CoSIL** | **0.410** | **0.527** | **0.213** | **0.241** | **1.00%** |
| Qwen2.5-Coder-14B | Agentless-FL | 0.537 | 0.618 | 0.187 | 0.219 | 1.00% |
| Qwen2.5-Coder-14B | OrcaLoca | 0.433 | 0.455 | 0.170 | 0.229 | 6.33% |
| Qwen2.5-Coder-14B | LocAgent | 0.510 | 0.572 | 0.090 | 0.192 | **22.33%** |
| Qwen2.5-Coder-14B | **CoSIL** | **0.583** | **0.668** | **0.203** | **0.255** | **0.33%** |
| Qwen2.5-Coder-32B | Agentless-FL | 0.583 | 0.669 | 0.247 | – | – |
| Qwen2.5-Coder-32B | **CoSIL** | ≥0.583 | – | ≥0.247 | – | – |

**Two things worth stealing, both cheap:**

* **The empty-rate column is a first-class metric the SWE-bench literature usually hides.** LocAgent-7B/14B produces *nothing usable* **21–22%** of the time when driven by a small generic model, whereas CoSIL drops to **0.33–1.00%** via Reflective Alignment. In an ADK harness where a malformed tool call is a wasted turn, **format-repair is worth more than retrieval gains**. This is publication-grade evidence for spending LoRA capacity on format rather than knowledge.
* **A per-query dynamically constructed call graph** (Phase 1) sidesteps "I cannot repair the shipped static graph" entirely: build the graph you need, from the files you have already read, on demand.

**CONTRADICTS §4 of priorart.md:** §4 (and this theme's framing) treats the shipped AST graph as the thing to use. CoSIL's result is that a **dynamically constructed** module/function call graph, scoped to the issue's files, beats a persistent index built by a larger model plus an agent. At 31B-class scale this argues for *building graphs per issue from retrieved nodes* rather than pre-computing a global one.

### 1.4 CodexGraph (2408.03910) — the graph *database* interface

[CodexGraph](https://arxiv.org/abs/2408.03910) indexes the repository into a **Neo4j graph database** and has the agent write **Cypher queries** against it, evaluated on CrossCodeEval, SWE-bench and EvoCodeBench. Its stated motivation: *similarity retrieval has low recall in complex tasks*, while task-specific APIs do not generalize.

**Portable idea (and the one to actually adopt):** do **not** let the model free-walk the graph. Give it a **small typed query vocabulary**: neighbors(id, rel_types, hops), subgraph(ids), callers_of(id), callees_of(id), importers_of(module), subclasses_of(class). The shipped `get_code_subgraph` already *is* this if you constrain its arguments. CoSIL's pruner and LocAgent's typed `TraverseGraph(entity_types, relation_types)` are the same design conclusion reached independently.

### 1.5 GraphCoder (2406.07003) — the *dependence* graph, not the call graph

[GraphCoder](https://arxiv.org/abs/2406.07003) is a **retrieval-augmented repository-level code-completion** system, and the one paper in this theme list whose graph is built from **control-flow and data/control-dependence** rather than calls. Its **Code Context Graph (CCG)** captures the completion target's context; a **coarse-to-fine** retrieval then finds *context-similar* snippets in the same repo.

**Measured:** exact-match gains of **+6.06 (code match)** and **+6.23 (identifier match)** over retrieval-augmented baselines, *while using less time and space*.

**Relevance:** CCG is the concrete answer to "what does a *data-flow* edge buy you?" — the authors' claim is that dependence is "a more structured way to capture the completion target context than the sequence-based context used in existing retrieval-augmented approaches." It is a **completion** benchmark, not SWE-bench, so transfer the *edge type*, not the magnitude.

### 1.6 CodePlan (2309.12499) — planning over a dependency graph, not a call graph

[CodePlan](https://arxiv.org/abs/2309.12499) (Proc. ACM SE / FSE 2024) frames repository-level coding as **planning**: it synthesizes a multi-step **chain of edits** where each step calls an LLM on a code location, with context derived from the whole repo, prior edits, and task instructions. The mechanism is **incremental dependency analysis + change may-impact analysis + adaptive planning**. Evaluated on C# package migration and **Python temporal code edits**.

**Why it is in this theme but should not be over-read:** CodePlan's graph is a **dependency/impact** graph for *sequencing edits*, not a localization graph. It is the right citation for **"one edit at a time, re-analyze after each"** — the discipline that keeps a small model from producing a multi-hunk patch that satisfies FAIL_TO_PASS and breaks PASS_TO_PASS. It is the wrong citation for localization accuracy.

⚠️ **CodePlan = arXiv 2309.12499, NOT 2403.18624.** 2403.18624 is *PrimeVul* (vulnerability detection). Anyone keying off the ID in a task list will land on the wrong paper.

### 1.7 AutoCodeRover (2404.05427) — AST search + SBFL, and the SBFL caveat

[AutoCodeRover](https://arxiv.org/abs/2404.05427) (ISSTA 2024) works on a **program representation** (AST classes/methods) rather than a file collection, and uses **spectrum-based fault localization** when tests are available. §4 of the prior doc already covers the crucial caveat: **SBFL needs a failing test**, and the competition hides `test_patch`. **This remains correct and is not contradicted by anything in this pass.** The salvageable half of AutoCodeRover is AST-scoped retrieval; the SBFL half degenerates to "run the existing suite as a regression oracle."

### 1.8 CodeR, SWE-Fixer, Agentless, OrcaLoca, KGCompass

| System | Mechanism | Headline | Note |
|---|---|---|---|
| **CodeR** [2406.01304](https://arxiv.org/abs/2406.01304) | Multi-agent + **pre-defined task graphs** (analysis → reproduction → localization → repair → verification) | **28.33%** SWE-bench Lite, single submission | Transferable part is **typed hand-offs between stages**, not the agent count |
| **SWE-Fixer** [2501.05040](https://arxiv.org/abs/2501.05040) | **BM25** + lightweight LLM for coarse-to-fine **file** retrieval; a second LLM for editing; 110K issue/patch training set | **23.3% Lite / 30.2% Verified** (open models) | A pure-BM25 *retrieval* stage is competitive enough to be the front half of a published SOTA open system. Confirms F3. |
| **Agentless** [2407.01489](https://arxiv.org/abs/2407.01489) | 3-stage; hierarchical localize (repo-tree prompt + **embedding retrieval over 512-token chunks, 0 overlap**) → repair (Search/Replace diff, **10 patches**) → validate (**40 reproduction tests**, majority vote on normalized AST-diff) | **32.00% / 96 fixes**, **$0.70** | Retro-verified from primary source: `text-embedding-3-small`, top-3 files, ±10-line context window. Reproduction tests are *executed* and filtered for "Issue reproduced". |
| **OrcaLoca** [2502.00350](https://arxiv.org/abs/2502.00350) | Priority-based action scheduling + action decomposition with relevance scoring + **distance-aware context pruning** (ICML 2025) | **65.33% function match rate**, +6.33 pts downstream | Same idea as CoSIL's pruner |
| **KGCompass** [2503.21710](https://arxiv.org/abs/2503.21710) | Repository-aware **knowledge graph** linking issues + PRs to files/classes/functions; narrows to **20 functions**; **path-guided repair** over KG-mined entity paths | **58.3% single-LLM repair**, **56.0% function-level location**, **$0.20/repair**; **89.7%** of localized bugs have **no explicit location hint** and require multi-hop traversal | The 89.7% figure is the strongest quantitative argument in the literature for *graph traversal as opposed to issue-text reading* |

**KGCompass is the strongest graph-guided localization result on SWE-bench Lite (56.0% function-level location, 58.3% repair with one LLM) and is not in the prior doc.** Note that 58.3% is **not** directly comparable to Agentless's 32.00% or CodeR's 28.33%: KGCompass's number is single-LLM repair under its own protocol, and the [2603.29067](https://arxiv.org/abs/2603.29067) reproduction reports its **baseline at 29.3%** under a different harness. **Never mix these tables.**

### 1.9 Repository Memory (2510.01003) and the negative result next to it

§4 cites [Improving Code Localization with Repository Memory](https://arxiv.org/abs/2510.01003) — non-parametric memory from **commit history + linked issues**, improving LocAgent on SWE-bench Verified and Live.

**New countervailing evidence:** *Historical Artifacts Do Not Measurably Improve Knowledge Graph-Augmented Issue Resolution* ([IEEE 11700062](https://ieeexplore.ieee.org/document/11700062)). [UNCERTAIN] — abstract not open-access; I have the title and venue, not the numbers. **Action: before building a git-log memory module, find this paper's PDF.** Two directly opposed claims about history-derived memory is exactly the kind of disagreement to resolve with a 2-hour experiment on the 129 public dev tasks rather than more reading.

---

## 2. The localization-accuracy question, answered with numbers

### 2.1 Marginal value of each retrieval modality (file level, Acc@1, SWE-bench Lite)

| Rung | Method | File Acc@1 | Δ over previous rung | Source |
|---|---|---|---|---|
| 0 | BM25 (sparse) | 38.69 | – | [LocAgent T4](https://arxiv.org/abs/2503.09089) |
| 1 | Best *general* dense (E5-base-v2) | 49.64 | **+10.95** | LocAgent T4 |
| 2 | Best *code-specific* dense (CodeRankEmbed-137M) | 52.55 | **+2.91** | LocAgent T4 |
| 3 | LLM prompting over repo tree (Agentless, GPT-4o) | 67.15 | **+14.60** | LocAgent T4 |
| 4 | + agentic tool loop (OpenHands/SWE-agent, Claude-3.5) | 76.28–77.37 | **+9.1 to +10.2** | LocAgent T4 |
| 5 | + heterogeneous graph, 7B LoRA fine-tune | 70.80 | −6.6 vs (4) | LocAgent T4 |
| 6 | + heterogeneous graph, 32B LoRA fine-tune | 75.91 | **+5.1 vs (5)** | LocAgent T4 |
| 7 | Structural expansion on a lexical seed, **fixed hyperparameters** | **+11.8 pts** Acc@5 | **+11.8** | [LARGER](https://arxiv.org/abs/2605.16352) |
| 8 | + language-server navigation graph + semantic cards (Gemma **4B**) | **82.67 File Hit@10** (from 68.33) | **+14.34** | [SemNav](https://arxiv.org/abs/2609.31176) |
| 9 | Issue-conditioned **LLM query expansion** on a hierarchical retriever | **0.751 R@10 / 0.587 MRR@10** | over 0.734/0.571 flat hybrid | [feature-location-benchmark](https://github.com/philippmelikidis/feature-location-benchmark) |
| 10 | **In-domain contrastive SFT** of the retriever (Qwen3-8B-SFT) | **32.8 NDCG@10 / 66.4 R@100** on CORE-Bench L2 | from 20.3/48.0 | [CORE-Bench](https://arxiv.org/abs/2606.11864) |

**Marginal-value conclusions:**

1. **Sparse→dense is the biggest single retriever jump (+10.95)** — but *adding an LLM to read the repo tree is bigger (+14.60)*.
2. **"Code-specific" embeddings add only +2.91 over a general text embedding at file level**, but **+12.40 at function Acc@5** (51.82 vs 39.42). **If you localize at function granularity, use a code embedding; at file granularity the choice barely matters.**
3. **Graph + small fine-tuned model ≈ agent + large model.** LocAgent-7B(ft) 70.80 ≈ Agentless-GPT-4o 67.15, and LocAgent-7B(f) *beats* SWE-agent-GPT-4o (57.30). Graph structure substitutes for parameters.
4. **Structure beats semantics at the margin, when anchored in lexical.** LARGER gets +11.8 with *fixed* hyperparameters; SemNav gets +14.34 with a **4B** model. Both anchor on lexical matches first.

### 2.2 What happens *after* localization succeeds — the headroom collapse

[Beyond Localization](https://arxiv.org/abs/2603.29067) (2026) is the most important 2026 result for this project because it measures the *ceiling*, not the method.

**Oracle Localization** injects the gold patch's pre-patch file + line spans into each system's candidate set (never the patch text). SWE-bench Lite, 300 instances:

| System | Baseline success | Oracle success | Baseline completion | Oracle completion | Success among completed (oracle) |
|---|---|---|---|---|---|
| Agentless | 28.0% (23.2–33.3) | **40.3%** (34.9–46.0) | 84.7% | 99.0% | 40.7% |
| KGCompass | 29.3% (24.5–34.7) | **43.0%** (37.5–48.7) | 90.0% | 98.7% | 43.6% |
| ExpeRepair | 32.7% (27.6–38.2) | **39.0%** (33.7–44.6) | 92.0% | 98.0% | 39.8% |

Paired: Agentless +12.3 pts (46 wins / 9 losses, McNemar p = 4.34e−7); KGCompass +13.7 (54/13, p = 4.47e−7); ExpeRepair +6.3 (43/24, p = 2.71e−2). Under GPT-4.1: Agentless 74→109/300, KGCompass 55→126/300.

**Baseline localization audit (their Table 4):**

| System | Gold file in set | Gold file top-1 | Gold file top-5 | Success **with** gold span | Success **without** gold span |
|---|---|---|---|---|---|
| Agentless | 82.3% | 71.7% | 82.3% | 38.1% | 1.2% |
| KGCompass | 65.3% | 35.0% | 51.7% | – | – |

**Three hard conclusions:**

1. **Perfect localization caps you near 40–43%.** The remaining ~57–60% of failures are in context construction, patch generation, or validation — not in finding the file.
2. **Localization is nonetheless a gate, not a gradient.** Success *with* a gold span is 38.1% vs **1.2%** without. Once the gate is open, extra localization precision is nearly worthless.
3. **Wrapper choice can be worth more than oracle localization.** Under a *common* repair wrapper, Agentless's oracle gain collapses to +1.3 pts (35.7% → 37.0%), but under a *shared-builder* oracle it reaches **51.0% (+15.3)**. KGCompass and ExpeRepair retain most of their gain under the shared wrapper (17.0 → 50.3, and 40.3 → 51.3). **How you format localized evidence into the prompt dominates whether localization helps at all.**

**CONTRADICTS §1.6/§4 of priorart.md:** the prior doc names **"Graph-native Agentless"** as the clean novel paper-track contribution. 2603.29067 has already shown that the marginal return on localization improvements is bounded and small. A paper whose thesis is "better localization ⇒ better repair" is now falsifiable *before* you run it. **Pivot the thesis** to (a) *how localized evidence should be packaged for a 4-bit 31B under a 32k window* (the wrapper effect above is a ~14-point lever and is barely studied), or (b) *graph repair / representation quality* (§3), which is measurable with zero GPU and unpublished for this artifact class.

### 2.3 The retrieval ceiling on *repository-state* retrieval (CORE-Bench, EMNLP 2026)

[CORE-Bench](https://arxiv.org/abs/2606.11864) is the first benchmark matching this competition's actual retrieval problem: **632 repos, 5,061 queries, 9.38M repository chunks, 10.42 relevant chunks per query**, built from SWE-bench-family instances checked out at the **pre-PR commit** — exactly the competition's setup.

**Level-2 (issue-to-edit localization), NDCG@10 / Recall@100:**

| Model | Params | L1 code understanding | **L2 issue-to-edit** | L3 broader context | L2 rewritten query |
|---|---|---|---|---|---|
| CodeRankEmbed | 137M | 47.4 / 78.6 | **12.1 / 32.9** | 22.5 / 28.6 | 13.8 / 37.9 |
| bge-m3 | 568M | 23.8 / 53.8 | 4.6 / 18.3 | 8.7 / 12.5 | 3.9 / 15.3 |
| Qwen3-Embedding-0.6B | 0.6B | 66.9 / 94.7 | 17.0 / 45.5 | 32.6 / 40.2 | 16.5 / 45.5 |
| jina-code-embeddings-1.5b | 1.5B | 56.2 / 88.7 | 17.0 / 48.5 | 31.6 / 42.7 | 14.9 / 46.4 |
| Qwen3-Embedding-4B | 4B | 72.7 / 96.9 | 18.3 / 46.9 | 32.8 / 40.8 | 17.3 / 46.2 |
| e5-mistral-7b-instruct | 7B | 54.7 / 86.4 | 18.3 / 51.7 | 33.9 / 44.4 | 17.4 / 49.9 |
| **SweRankEmbed-Large** | 7B | 45.4 / 79.1 | **22.4 / 52.1** | 34.4 / 42.4 | **21.7 / 49.7** |
| Qwen3-Embedding-8B | 8B | 71.7 / 96.9 | 20.3 / 48.0 | 34.4 / 41.5 | 17.2 / 45.1 |
| **Qwen3-0.6B-SFT** (in-domain) | 0.6B | 58.1 / 90.3 | **26.5 / 59.4** | 44.5 / 54.4 | 25.5 / 58.6 |
| **Qwen3-4B-SFT** | 4B | 59.8 / 90.5 | **30.3 / 66.0** | 49.2 / 61.6 | 27.3 / 64.3 |
| **Qwen3-8B-SFT** | 8B | 63.0 / 92.5 | **32.8 / 66.4** | 50.2 / 61.4 | 29.2 / 64.0 |

**This is the most important quantitative table in Theme 2.** Three readings:

1. **Off-the-shelf retrieval collapses at repository scale.** The best non-SFT retriever gets **NDCG@10 = 22.4** on Level-2 while scoring **45.4–72.7** on Level-1. Issuing an off-the-shelf embedding model against a 9.4M-chunk repo corpus and hoping for localization is empirically indefensible.
2. **A 0.6B model trained in-domain beats every 7B–8B off-the-shelf model** (26.5 vs 22.4 NDCG@10; 59.4 vs 52.1 R@100). **Domain supervision, not scale, is the lever.** If you train *anything*, train the retrieval/reranking side first — it is cheaper than patch generation and the prior is much stronger.
3. **Query rewriting *hurts* in this benchmark** (L2-Rw is lower than L2 for every model: 20.3→17.2 for Qwen3-8B; 22.4→21.7 for SweRankEmbed). This is **CONTRADICTS §4 of priorart.md**, which elevates LLM query expansion to "the real lever" on the strength of the feature-location-benchmark (0.734→0.751 R@10). **The two benchmarks disagree.** CORE-Bench's rewrites *shorten and de-boilerplate* the query, stripping the exact error strings, stack traces and identifier names that BM25 and code embeddings key on. **Resolution: expansion (adding hypothesized symbol names) ≠ rewriting (paraphrasing the issue). Do expansion; never paraphrase.**

---

## 3. Repairing and enriching the shipped graph — the concrete recipe

### 3.0 What is actually missing

The shipped artifact (per §4.1 of priorart.md, sourced from `main_data-description.md`) is a NetworkX **directed multigraph**: nodes are fully-qualified Python symbols with `id`, `name` and full `text`; edges are structural relations with a `type` (e.g. `calls`) and a parallel-edge `key`. Reported defects: **only `calls` edges**, **no async nodes**, **129/256 files arrive 0-byte**, and `search_similar_code` matching **symbol names rather than free text**.

| Missing relation | Why it costs you | Cheapest fix | Evidence it matters |
|---|---|---|---|
| **containment** (dir→file→class→function) | You cannot navigate *up* from a function to its module, so "which files should I look at" is unanswerable | Reconstructible from `id` string splitting (`module.Class.method`) plus the file path — **trivial, no parsing** | Every graph system in §1 has it; LocAgent calls it "the single tree" that "supports standard codebase-navigation operations" |
| **import** | Cross-module dependencies that "transcend directory boundaries" are invisible | `ast.walk` for `Import`/`ImportFrom`; resolve to graph node ids via a name map | LocAgent `import` edge type; [2512.12117](https://arxiv.org/abs/2512.12117) finds cross-file evidence missed by pure text similarity in **62%** of architectural queries |
| **inherit** | Liskov-substitution bugs (very common in httpx/fastapi) live on the subclass and are fixed on the base, or vice versa | `ast.ClassDef.bases`; map to node ids | LocAgent `inherit`; `get_code_neighbors` is far more useful with it |
| **missing `calls` edges** (dynamic dispatch, higher-order, `getattr`, closures, decorators) | Under-approximation: **PyCG recall ≈ 69.9%** on real Python | Accept it; recover at *runtime* by running the repo's own test suite under `sys.setprofile` / `sys.settrace` | [PyCG 2103.00587](https://arxiv.org/abs/2103.00587): precision ~99.2%, **recall ~69.9%**; JARVIS improves "at least 20% higher recall" over PyCG ([2305.05949](https://arxiv.org/abs/2305.05949)) |
| **async / await edges** | fastapi and httpx are *async-first*; a calls-only graph systematically misses the dependency you most need | Treat `async def`, `await`, `async with`, `async for` as **distinct node attributes / edge types**; see §3.3 | GRAPHIA shows the analogous JS problem is fixable "with imperfect labels"; SemNav resolves relations **on demand via a language server** |
| **data-flow / dependence** | Needed when the bug is a value flowing through three functions | Scalpel's def-use + DDG, or PyFlow (IFDS) if it runs offline | [GraphCoder](https://arxiv.org/abs/2406.07003) +6.06 EM / +6.23 identifier match |
| **type / annotation edges** | Free for the large annotated fraction of modern Python | Walk `arg.annotation` / `returns`; add `type-ref` edges | [CPyGraph 2609.25083](https://arxiv.org/abs/2609.25083): **91.40% candidate precision, 100% recall** on 201 package-level programs with Andersen points-to + call graph grown to a fixed point |

### 3.1 The rank-ordered recipe (do these in order; stop when the measurement stops improving)

**Step 0 — cheap, always do it (no new parsing, minutes of CPU).**
Reconstruct **containment and file structure entirely from `id` + `name` + file path strings.** Given `fastapi.routing._prepare_response_content` you get module=`fastapi.routing`, enclosing class = none, function = `_prepare_response_content` by splitting on ".". Build a `module → [symbols]` inverted index, a `symbol → module` map, and a module-level containment tree from the dotted path.

This alone converts a flat bag of symbols into LocAgent's "single tree," which its authors credit for supporting standard navigation. **Cost: one pass over the JSON. Do it before anything else.**

**Step 1 — import edges (pure `ast`, no third-party deps).**

```python
for node in ast.walk(tree):
    if isinstance(node, ast.Import):          # import a.b.c [as x]
        ...
    elif isinstance(node, ast.ImportFrom):    # from .rel import name [as y]
        ...  # resolve relative level against the module's package
```

Resolve each imported *name* against the symbol-name index; emit file→symbol or file→module edges with `type="imports"`. **Record the alias** (`import numpy as np`) — alias-aware resolution is exactly what PyCG/Pyan/Depends historically got wrong, and the reason code2graph/Pyan underperform (PyCG's §II-B is an extended critique of this).

**Step 2 — inheritance edges (`ast.ClassDef.bases`), and invoke→instantiation splits.**
LocAgent distinguishes *invoking* a class (= instantiation) from invoking a function. Emit `type="inherits"` and `type="instantiates"` separately. In httpx this separates "this is a subclass of BaseTransport" from "this constructs a Request" — entirely different retrieval signals.

**Step 3 — re-derive `calls` edges *within* the graph, including the ones the shipped graph dropped.**
For each node, parse `node["text"]` and resolve every `ast.Call` whose `func` is a `Name` or `Attribute`:

* exact match on the local scope's symbol table → `calls` (self / same module);
* match on an imported alias → `calls` (cross-module);
* `self.method()` → resolve through the enclosing class **and its MRO** → `calls` (this edge dominates fastapi/httpx and is the single most likely omission);
* unresolved → `type="dynamic-unknown"` **with the callee name as an attribute**. **Keep unresolved edges.** The callee *name* is itself a high-value retrieval token even when the target node cannot be resolved; dropping them is what makes the graph feel empty.

**Step 4 — async/await edges (§3.3).**

**Step 5 — data-flow (only if Steps 0–4 measurably plateau).** Options ranked by offline-friendliness:

1. **Scalpel** (Li, Wang, Quan) — the canonical Python static-analysis framework with def-use chains and a DDG. Not on arXiv; cite the EMSE 2024 article. [UNCERTAIN] — DOI/volume not verified.
2. **[PyFlow 2608.07026](https://arxiv.org/abs/2608.07026)** (2026) — a generic **IFDS** framework for Python with a multi-stage IR pipeline, supergraph construction, fixed-point iteration and summary caching; evaluated against 8 Python SAST tools (DevSkim, Dlint, Bandit, Bearer, CodeQL, Pysa, Semgrep, Snyk) on an ICSE'26 synthetic + real-world benchmark, achieving **best aggregate recall and F1 among all nine tools**. It targets *taint* analysis, so using it for retrieval features is your contribution, not theirs.
3. **[CPyGraph 2609.25083](https://arxiv.org/abs/2609.25083)** — C++ framework over **native CPython bytecode**, version-aware across CPython 3.10–3.14 (1,328 of 1,334 version-invariant queries agree). An operand-stack-aware **Andersen points-to analysis and call graph grow together to a fixed point**, supporting exception-aware CFGs, block-level CDGs and interprocedural DDGs. **91.40% candidate precision / 100% recall** (94.97% precision at full sensitivity), and it **matches PyCG on PyCG's own 112-program benchmark**. It also "records unresolved dynamic behavior through typed coverage summaries" — the exact keep-the-unresolved-edge idea from Step 3, published as a reason to trust it.

**Step 6 — runtime edges from the repo's own test suite (the highest-value *new* information).**
At eval the 12 h budget covers sandbox setup and the repo ships with its test suite. Instrument with `sys.setprofile` (or `sys.settrace`), run the existing tests, and emit `type="observed-call"` edges with a **hit count**. This turns unresolved `dynamic-unknown` edges into real ones for exactly the code paths the tests cover, and gives a coupling signal for the prompt — the direct offline port of the Repository-Memory idea to a graph that has no history. **Caveat: the edge set is biased toward tested code, and the bug is often in untested code. Use it as an edge-confidence prior, not a filter.**

### 3.2 Recovering *lossy* graphs in general — what the literature actually recommends

1. **Learn the missing edges (link prediction).** [GRAPHIA ("Call Me Maybe") 2506.18191](https://arxiv.org/abs/2506.18191) frames missed call edges as **link prediction on full program graphs** with multiple edge types, using a GNN. Evaluated on **50 popular JavaScript libraries, 163K call edges (150K static + 13K dynamic)**, with program graphs of **6.6M structural + 386K semantic edges**. It learns from **imperfect labels** — static edges from existing tools and dynamic edges from tests, from the same *or different* projects. Results: the correct target is ranked **top-1 in over 42%** of unresolved call sites and **within the top 5 in 72%**. It explicitly notes that because call graphs are sparse, **ROC-type metrics are inappropriate**; rank function definitions per unresolved call site instead.
   **Direct relevance:** GRAPHIA is the published answer to "the graph is incomplete and I cannot run a full points-to analysis." But note the transfer cost: 150K static + 13K dynamic edges across 50 repos. You have 4 public repos and no internet at eval. **You would have to train the link predictor offline on fastapi/rich/requests/httpx and hope it transfers to private repos.** That is a genuine paper-track experiment and a genuine generalization risk.
2. **Recover the *semantics* from a language server, on demand.** [SemNav 2609.31176](https://arxiv.org/abs/2609.31176) builds a **Semantic Navigation Graph** that "resolves program relations **on demand** through a language server, enabling direct navigation to related entities across files." Measured: **File Hit@10 68.33% → 82.67%** with **Gemma 4B**, **48.2% reduction in working-context load** from Semantic Cards, and **downstream issue resolution 44.00% → 52.33%**. Offline constraints permitting (pyright/jedi are pure-Python and installable from wheels), **this is the highest-value graph repair available**, and it is strictly better than static repair because it is always consistent with the code as it exists now.
3. **Use a richer *native* representation instead of the AST.** [CPyGraph](https://arxiv.org/abs/2609.25083) works on **CPython bytecode**, not source ASTs, and reports **100% recall** with 91.4% precision. Bytecode has no async ambiguity: `await` is a `GET_AWAITABLE`/`SEND` sequence and coroutine calls are explicit. [UNCERTAIN] — C++ toolchain and offline build feasibility not assessed.
4. **Accept the under-approximation and design around it.** [PyCG](https://arxiv.org/abs/2103.00587): precision ~99.2%, **recall ~69.9%**. A calls graph is therefore a **high-precision, low-recall** signal: what it asserts is almost always true; what it omits is the danger. **Design accordingly: treat graph edges as *seeds* and lexical/dense retrieval as *recall recovery*.** This is precisely LARGER's "lexical anchor → structural expansion."

### 3.3 The async problem, concretely

The shipped graph has **no async nodes** and only `calls` edges. In fastapi and httpx — where essentially every handler, dependency, transport method and middleware is `async def` — this is a systematic blind spot, not a rounding error.

**What to build (pure `ast`, deterministic):**

| Python construct | Node attribute / edge to emit | Why |
|---|---|---|
| `async def f()` | node attribute `is_async=True` (**do not** create a separate node) | preserves symbol identity while marking coroutine-ness |
| `await g()` | edge `type="awaits"` f→g | direct dependency; semantically a *suspension point*, not a call |
| `async with C() as x` | edge `type="async-context"` f→C (via `__aenter__`/`__aexit__`) + `instantiates` | async context managers are the dominant resource pattern in httpx (`AsyncClient`) |
| `async for` | edge `type="async-iter"` (via `__aiter__`/`__anext__`) | streaming responses |
| `asyncio.gather(a(), b())` / `TaskGroup` | edge `type="concurrent"` from caller to **each** awaited coroutine; collectively tagged `concurrency-group=<id>` | **this is the whole point** — the graph cannot currently express "these two functions are concurrent siblings," which is exactly the dependency shape of an ordering bug |
| `@asynccontextmanager` / `yield` in an async generator | edge `type="async-gen"` | FastAPI dependency injection |
| `run_in_executor` / `to_thread` | edge `type="offloads"` | bridges async→sync; a calls-only graph puts the sync callee in a disconnected component |

**Evidence this is the right abstraction:** the async-program-analysis literature (e.g. Sotiropoulos et al.'s λq calculus for asynchronous JavaScript) exists precisely because event-loop/asynchrony semantics are *not* captured by naïve call graphs. [UNCERTAIN] — I located the thesis and tech report but did not read the calculus; treat the *specific* edge taxonomy above as an engineering recommendation, not a cited result. **The general claim is safe:** GraphCoder's +6.06 EM for *dependence* edges over sequence context, and GRAPHIA's whole thesis that static call graphs of dynamic languages "are neither sound nor complete," both support enriching the edge alphabet.

**CONTRADICTS the framing of this theme's brief:** "no async nodes" is primarily an **edge-type** problem, not a node problem. Splitting `async def f` into a separate node breaks every existing `calls` edge pointing at `f` and makes `get_code_neighbors` return a disconnected component. **Mark the node; enrich the edges.**

---

## 4. Strongest graph-guided localization agents — exact architectures

| System | Graph | Node set | Edge set | Search mechanism | Local model | Headline |
|---|---|---|---|---|---|---|
| **[SemNav](https://arxiv.org/abs/2609.31176)** | **on-demand** Semantic Navigation Graph resolved via a **language server** | entities across files | resolved live (LSP) | deterministic retrieval seeds a broad candidate set; agent refines; **Candidate Workspace** records each candidate *with its evidential basis*; **Semantic Cards** give compact source-grounded entity roles | **Gemma 4B** | **File Hit@10 68.33 → 82.67**; context load −48.2%; resolution 44.00 → 52.33% |
| **[LocAgent](https://arxiv.org/abs/2503.09089)** | persistent heterogeneous directed | directory, file, class, function | contain, import, invoke, inherit | LLM CoT: keyword extract → SearchEntity → TraverseGraph (type-aware BFS with direction + hops + entity-types + relation-types) → RetrieveEntity → rank; **reciprocal-rank consistency across iterations** | Qwen2.5-Coder-7B/32B LoRA | **75.91 File Acc@1 (32B)**; 92.70 Acc@5; −86% cost |
| **[KGCompass](https://arxiv.org/abs/2503.21710)** | repository-aware knowledge graph | issues, PRs, files, classes, functions | links + mined **entity paths** | narrow to **20 functions**; path-guided repair walks KG entity paths as structured evidence | single LLM | **58.3% repair**, **56.0% function location**, $0.20; **89.7%** of localized bugs need multi-hop traversal |
| **[LARGER](https://arxiv.org/abs/2605.16352)** | repository graph, **no external DB, no new tools** | symbols | imports, call chains, type hierarchies, code–test links | **lexically anchored active-set**: lexical matches → graph anchors → **confidence-filtered local expansion inside the agent's existing loop** | existing CLI agents | **+13.9 pts** LocBench File Acc@5 tuned; **+11.8 pts** fixed hyperparameters |
| **[CoSIL](https://arxiv.org/abs/2503.22424)** | **per-query dynamic** module call graph → function call graph | module, function | calls (module-level, then function-level) | two-phase iterative BFS with an **LLM boolean pruner** that rejects nodes *and* their expansions; **Reflective Alignment** reformats output in a short context at the end of each phase | Qwen2.5-Coder-7B/14B/32B, **no training** | **43.3% Top-1 Lite / 44.6% Verified**; ER 0.33–1.00% vs LocAgent's 21–22%; $0.02–$0.34 |
| **[OrcaLoca](https://arxiv.org/abs/2502.00350)** | repository graph + search | functions | calls | **priority-based scheduling** of LLM-guided actions + **action decomposition with relevance scoring** + **distance-aware context pruning** | LLM agent | 65.33% function match; +6.33 pts downstream (ICML 2025) |
| **[FeatLens](https://arxiv.org/abs/2609.26480)** | **task-specific seed graph built dynamically** from a feature index | function-level entities + features | semantic-structural | **personalized PageRank** on the seed graph to select a compact reasoning graph; replaces persistent graph maintenance and LLM exploration with deterministic retrieval | deterministic retrieval | best DR@15 among sparse/dense/graph baselines: **0.501 (DevEval) / 0.460 (EvoCodeBench)**; DIR@1 52.91% (DeepSeek-V3.2), 53.58% (GPT-5-mini) |
| **[LingmaAgent / RepoUnderstander](https://arxiv.org/abs/2406.01422)** | hierarchical + function-call graph, condensed top-down | files, classes, functions | containment, calls | **MCTS**-guided exploration | LLM | +18.5% *relative* over SWE-agent on Lite; 16.9% of in-house issues auto-resolved in production at Alibaba |
| **[CodexGraph](https://arxiv.org/abs/2408.03910)** | Neo4j graph database | code entities | multiple | agent writes **Cypher** | LLM | CrossCodeEval, SWE-bench, EvoCodeBench |
| **[A²Agent](https://arxiv.org/abs/2608.29831)** | (RL over an agent's localization actions, not a graph artifact) | – | – | **per-turn reward sequence rewarding both discovery and commitment** of gold regions + **action-level advantage** grouping turns by exploration context | 4B model | **+1.58% avg F1 on Verified, +8.55% on Pro**; **4B beats baselines up to 8× larger** (EMNLP 2026) |
| **[CodeScout](https://arxiv.org/abs/2603.17829)** | **none — plain Unix terminal** | – | – | RL-trained code-search agent with **no repository graph and no specialized tools** | RL-trained open model | superior/competitive vs **2–18× larger** base and post-trained LLMs; sometimes approaches Claude Sonnet with specialized scaffolds |

**Three architecture lessons:**

1. **The graph must be *typed* and the traversal controlled.** Every strong system restricts the search: LocAgent by entity/relation types, CoSIL by an LLM pruner, OrcaLoca by priority scheduling, LARGER by confidence filtering. **None lets the model free-walk.** For ADK, this means `get_code_subgraph` calls should be generated by a **deterministic policy**, not chosen freely by a 31B model.
2. **The best 2026 systems all *anchor on lexical* first.** LARGER is explicit ("lexically anchored"); SemNav uses "deterministic retrieval to seed a broad candidate set." This resolves the BM25-vs-dense question: **use BM25 to find the vocabulary, use the graph to find the structure.**
3. **[CodeScout](https://arxiv.org/abs/2603.17829) is a genuine counter-current.** With an effective RL recipe, **a plain Unix terminal with no graph at all** reaches results competitive with 2–18× larger models. The honest reading: **graph scaffolding is a large win for a fixed, untrained model (LocAgent-7B > Agentless-4o) but a smaller win once you can RL-train the search policy.** Freeze the base model ⇒ the graph is worth more. Fine-tune the search policy ⇒ the graph is worth less. Since LoRA-only SFT is the available training lever here and RL is not, **the graph is worth more for this submission.**

---

## 5. Sparse/dense/hybrid fusion — what to implement, with numbers

### 5.1 The fusion methods

* **RRF (Reciprocal Rank Fusion)** — Cormack, Clarke & Buettcher, SIGIR 2009, *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*, [ACM DL](https://dl.acm.org/doi/10.1145/1571941.1572114). Fuses **ranks**, not scores: RRF(d) = Σ over retrievers r of 1/(k + rank_r(d)), with **k = 60** the standard constant. The point of RRF is that it needs **no score normalization** across incomparable retrievers — exactly your problem when fusing a 256-d cosine against a BM25 score. [UNCERTAIN] — the 2009 paper is pre-arXiv; the formula and k=60 are standard but I did not read the source PDF this pass.
* **SPLADE** ([arXiv 2107.05720](https://arxiv.org/abs/2107.05720), SIGIR'21 short) — learned sparse retrieval via explicit sparsity regularization plus a log-saturation effect on term weights, yielding "highly sparse representations and competitive results with respect to state-of-the-art dense and sparse methods," trained end-to-end in a single stage. SPLADE-style expansion is *still named as useful* in CORE-Bench for "exact identifiers, APIs, file names, stack traces, and configuration keys" ([2606.11864](https://arxiv.org/abs/2606.11864) §2.2).

### 5.2 Measured fusion gains

| Setup | Sparse | Dense | Hybrid / added channel | Δ | Source |
|---|---|---|---|---|---|
| Python issue localization (918 issues, 5 projects) | BM25 | bge / Qwen3 | flat hybrid R@10 **0.734** / MRR@10 **0.571** | vs hierarchical w/o expansion 0.698/0.562 → **+0.036** | [feature-location-benchmark](https://github.com/philippmelikidis/feature-location-benchmark) |
| + LLM query expansion (hierarchical) | – | – | **0.751 / 0.587** | **+0.017 R@10** over flat hybrid; McNemar p<0.0001 at n=918 | same |
| Citation-grounded code comprehension (30 Python repos, 180 queries) | BM25 | BGE | **+ Neo4j graph expansion via import relationships** | **+14 to +18 pts** over single-mode; **92% citation accuracy, zero hallucinations**; cross-file evidence missed by pure text similarity in **62%** of architectural queries | [2512.12117](https://arxiv.org/abs/2512.12117) |
| Repository issue-to-edit localization (CORE-Bench L2) | (lexical baseline reported) | best off-the-shelf dense 22.4 NDCG@10 | – | **in-domain SFT is the big lever: +10.4 NDCG@10** | [2606.11864](https://arxiv.org/abs/2606.11864) |

**Note the disagreement in magnitude.** The feature-location-benchmark reports fusion gains of **+0.036 R@10** (small); the citation-grounded paper reports **+14–18 points** (huge). The difference is *what is being fused*: **rank-level** fusion of BM25 and dense over the *same candidate pool* is a small win; adding a **structural expansion channel** (graph) is a large win. **Fuse modalities, not just scores.**

### 5.3 The recommended retrieval stack for this competition

Ordered by measured value per unit of engineering:

1. **Lexical seed (BM25 or grep).** Free via `run_command`; and `search_similar_code` reportedly matches **symbol names**, which is *closer to lexical than semantic*, so it belongs in this tier rather than the dense tier.
2. **Structural expansion over the repaired graph** (1–2 hops), confidence-filtered. **+11.8 to +14 pts** (LARGER, SemNav, 2512.12117).
3. **Dense reranking of the expanded candidate set** with a code embedding. The candidate set is now small, so the dense model does what it is actually good at: fine-grained ordering. **CodeRankEmbed is 137M params** and outscores 7B–8B general embeddings on CORE-Bench L2 (22.4 vs 20.3 NDCG@10) — cheap enough to serve offline alongside a 31B. ([2412.01007](https://arxiv.org/abs/2412.01007), ICLR 2025, CoRNStack: contrastive data with consistency filtering + mined hard negatives; the same paper's **reranker** "significantly improves ranking quality over the retrieved results" — a reranker is a **separate, cheaper artifact than a retriever and should be trained first**.)
4. **RRF** to merge the three rank lists without score normalization.
5. **LLM query expansion (add hypothesized symbol/file names)** — *not* rewriting/paraphrasing. See the CONTRADICTS note in §2.3.
6. **Do not** simply increase context length. See F5 and §6.

---

## 6. Long context for code — measured, and why 32,768 tokens is a design constraint

### 6.1 The canonical result

[Lost in the Middle](https://arxiv.org/abs/2307.03172) (Liu et al., TACL 2023), multi-document QA over NaturalQuestions-Open (2,655 queries, 100-token Wikipedia passages, Contriever-MSMARCO distractors):

| Model | Closed-book | Oracle (gold doc only) |
|---|---|---|
| LongChat-13B (16K) | 35.0% | 83.4% |
| MPT-30B-Instruct | 31.5% | 81.9% |
| GPT-3.5-Turbo | 56.1% | 88.3% |
| GPT-3.5-Turbo (16K) | 56.0% | 88.6% |
| Claude-1.3 | 48.3% | 76.1% |
| Claude-1.3 (100K) | 48.2% | 76.4% |

**GPT-3.5-Turbo's accuracy "can drop by more than 20%"; in the 20- and 30-document settings the worst-case position is *lower than closed-book* (56.1%)** — i.e. **stuffing context can make the model worse than giving it nothing.** Performance follows a **U-curve**: best at the very beginning (primacy) and very end (recency), degraded in the middle.

**Directly actionable for a 32,768-token window:**

| Finding | Consequence for the ADK prompt |
|---|---|
| Extended-context models are **not** better at *using* context when the input fits both windows (GPT-3.5-Turbo vs 16K "nearly superimposed") | A 32k window does not buy proportional usable capacity. Budget as if it were ~8–16k. |
| Increasing retrieval depth saturates long before retriever recall does: 20→50 docs = **~1.5%** (GPT-3.5-Turbo), **~1%** (Claude-1.3) | **Cap retrieved context.** More retrieved code is not more information. |
| **Query-aware contextualization** (query placed both *before* and *after* the documents) gives **near-perfect** key-value retrieval and weaker but real multi-doc QA gains | **Sandwich the issue statement: put it at the top and repeat it immediately before the generation instruction.** ~100 tokens; the cheapest known mitigation. |
| Even base (non-instruction-tuned) models show the U-curve | Instruction tuning is not the fix. Prompt *ordering* is. |
| Encoder-decoder models are robust — **but only within training-time sequence length** | Not applicable to Gemma-4 (decoder-only); cited for completeness. |

### 6.2 Long-context *code* specifically

* **CrossCodeEval** ([2310.11248](https://arxiv.org/abs/2310.11248), 4 languages) is built by a static-analysis pass that identifies completions which **strictly require cross-file context**. Finding: performance is poor when cross-file context is absent and **improves clearly when it is added**, but "the pinnacle of performance remains notably unattained even with the highest-performing model." **Cross-file context helps; it does not solve the task.**
* **RepoBench** ([2306.03091](https://arxiv.org/abs/2306.03091)) has three tasks — **R** (retrieval), **C** (completion), **P** (pipeline). The P task measures the **end-to-end** degradation caused by retrieval errors; RepoBench-R alone overstates retrieval quality's downstream value. **Evaluate retrieval inside the pipeline, not standalone** — worth adopting for the 129 public tasks.
* **OctoLong** ([2608.05141](https://arxiv.org/abs/2608.05141), 2026) is the most relevant long-context *training* result: a context-engineering pipeline instrumenting **an AST parser, a language server backend, and a package manager** to recursively retrieve code references, producing dependency-rich contexts of **millions of tokens**. Mid-training on **~50B tokens** (of which **~6.2B are OctoLong code contexts**) plus **~10B instruction tokens**, for models **600M–14B**. Finding: **supplanting just 12% of traditional long-context corpora with OctoLong data yields substantial gains in long-range retrieval, long-term state tracking, repository-level code understanding and downstream agentic tasks**, and also improves API usage in short-context coding. **This is the strongest published argument that long-context code ability is trainable rather than innate** — and the instrument list (AST + language server + package manager) is the §3 graph-repair toolkit repurposed as data generation. [UNCERTAIN] — the 12% figure and token counts are from the abstract; per-task deltas were not read.
* [UNCERTAIN] **"Context rot"**: search surfaced titles (*Context Poisoning as Extreme-Value Attention Interference in Long-Context LMs*, 2609.22101) and long-horizon agent context-management work (2609.36319) that I did **not** open. The claim "context degrades non-linearly with length even below the window" is widely repeated but unverified here.

### 6.3 What this means for the ADK 32,768-token window

The harness does **context compaction** (per `HARNESS_README.md`, not present locally). Given Lost-in-the-Middle:

1. **Never fill the window.** Target ≤50% occupancy. Tokens in the middle are not neutral — they can hurt.
2. **Order matters more than content.** System prompt + repo map at the top; the last tool observation immediately before the model speaks; the **issue statement repeated just before the generation instruction**.
3. **Aider's `--map-tokens` default of 1k** is not an arbitrary conservative choice — it is consistent with everything above. Keep the repo map small.
4. **Compaction should be *lossy and structural*, not summarization.** Replace full bodies with signatures + docstrings + the specific lines that matter (SemNav's Semantic Cards: **−48.2% context load** while *improving* File Hit@10). LocAgent's three snippet detail levels (`fold`/`preview`/`full`) are the same idea.

---

## 7. Learned / structural graph embeddings — and a warning about the shipped 256-d vectors

### 7.1 The lineage, and what it is good for

| Model | arXiv | Structure used | Built for | Transferable? |
|---|---|---|---|---|
| **code2vec** | [1803.09473](https://arxiv.org/abs/1803.09473) | paths in the **AST** | method-name prediction; 14M methods; **>75% relative improvement** over prior techniques; code vectors capture semantic similarities, combinations, analogies | Embeddings of *snippets*, not repo nodes. Not a localization tool. |
| **code2seq** | [1808.01400](https://arxiv.org/abs/1808.01400) | AST paths | sequence generation from structured code | As above |
| **GraphCodeBERT** | [2009.08366](https://arxiv.org/abs/2009.08366) | **data flow** (where-the-value-comes-from) as a semantic-level structure, deliberately *not* AST — "neat and does not bring an unnecessarily deep hierarchy" | code search, completion, summarization, with two structure-aware pretraining tasks | **The key design precedent for §3 Step 5**: data flow, not AST, is the efficient structure. Also a listed CORE-Bench baseline. |
| **node2vec / DeepWalk-style** | – (KDD 2016 / KDD 2014) | random walks over a graph | generic node embedding | [UNCERTAIN] — **no 2024–2026 paper found** applying this specifically to code call graphs for retrieval. Treat as unpublished for this use. |
| **GRAPHIA** | [2506.18191](https://arxiv.org/abs/2506.18191) | GNN over program graphs with syntactic + semantic edges | **call-edge link prediction** | **Yes, and it is the only current measured option.** Top-1 >42%, top-5 72% of unresolved call sites. |

### 7.2 Is a 256-d node embedding useful as a retrieval feature? — the honest answer

The prior doc flags the shipped 256-d vectors as unidentified with near-collapsed geometry (mean random-pair cosine **0.78–0.90**) and `search_similar_code` matching **symbol names, not free text**. Three conclusions:

1. **Near-collapse is disqualifying for cosine ranking.** If the mean random-pair cosine is 0.78–0.90, the *dynamic range* of similarity is tiny and ranking is dominated by noise. **A 256-d vector whose random-pair cosine is 0.85 is closer to a constant than a feature.** [UNCERTAIN] — these numbers come from the prior doc's reading of the data description; I could not re-verify locally (the dataset is not in this workspace).
2. **"Matches symbol names, not free text" means the tool is a *lexical* matcher** — which is *not* a defect. It aligns with F3/LARGER: **lexical anchoring is what you want first.** Re-purpose `search_similar_code` as the **seed generator** and do the expansion yourself.
3. **The literature does not support "small graph embeddings beat lexical baselines for localization."** I found **no** 2024–2026 paper reporting that 128–768-d graph node embeddings outperform BM25 or a code embedding on issue localization. CORE-Bench's Level-2 numbers are all text/snippet embedding models; every graph-based system (LocAgent, CoSIL, KGCompass, SemNav, LARGER) uses **graph *traversal* plus lexical/semantic text matching over node bodies** — **none uses a learned node embedding as the retrieval signal.** **This is a genuine gap: learned structural node embeddings for repository-level localization are, on the current public evidence, an unproven technique.** [UNCERTAIN] — absence of evidence over one search pass.

**Actionable:** do **not** build the pipeline on the 256-d vectors. Measure their **recall@k against the gold patch on the 129 public dev tasks on day one** (this is already Next-Action #2 in the prior doc). If file-level recall@10 is below ~40%, discard them and use BM25 + AST-derived names. Report the measurement — a negative result on the shipped embeddings is a legitimate paper contribution and answers a question the whole competition is asking.

---

## 8. Direct answers to the three brief questions

### Q1. Given AST call graphs with ONLY `calls` edges and no async nodes, what is the best published way to repair/enrich them cheaply?

**Ranked, cheapest-first, with the published basis for each:**

1. **Reconstruct containment, file/module hierarchy and a symbol index purely from the `id` strings** (zero parsing). Basis: LocAgent's `contain` tree is described as the structure that "supports standard codebase-navigation operations from existing works" ([2503.09089](https://arxiv.org/abs/2503.09089) §3.1).
2. **Add `import` and `inherit` edges with pure `ast`** (`ast.Import`/`ImportFrom` **with alias resolution**; `ast.ClassDef.bases`). Basis: LocAgent's 4-edge alphabet; [2512.12117](https://arxiv.org/abs/2512.12117) attributes **62%** of missed architectural evidence to cross-file relations and gets **+14–18 pts** from import-relationship graph expansion.
3. **Re-derive `calls` including `self.method()` via MRO, and keep unresolved calls as `dynamic-unknown` edges carrying the callee *name*.** Basis: PyCG's entire analysis is built on resolving assignment relations and the MRO ([2103.00587](https://arxiv.org/abs/2103.00587)); its near-99% precision means the graph's value is in what it *asserts*, so unresolved names remain high-value retrieval tokens.
4. **Add async edge types, not async nodes** (§3.3). Basis: alternative/dependence edge types measurably improve retrieval ([GraphCoder](https://arxiv.org/abs/2406.07003) +6.06 EM); static call graphs for dynamic languages "are neither sound nor complete" ([GRAPHIA](https://arxiv.org/abs/2506.18191)).
5. **Resolve relations on demand with a language server (LSP / pyright / jedi).** **Best measured option:** SemNav **68.33 → 82.67 File Hit@10** with a **4B** model and **−48.2%** context load ([2609.31176](https://arxiv.org/abs/2609.31176)). It sidesteps the stale-graph problem entirely.
6. **Recover edges at runtime** by profiling the repo's own test suite (`sys.setprofile`) → `observed-call` edges with hit counts. Basis: GRAPHIA learns from "dynamic edges from tests, either from the same or different projects" ([2506.18191](https://arxiv.org/abs/2506.18191)); this is also the offline analogue of the Repository-Memory idea ([2510.01003](https://arxiv.org/abs/2510.01003)).
7. **Learn the missing edges.** GRAPHIA's GNN link prediction: **top-1 >42%, top-5 72%** of unresolved call sites, on 163K edges across 50 JS libraries. Expensive to train, generalization risk from 4 public repos to private repos, but it is **the only method with a published recall number for exactly this task.**
8. **Data flow / dependence** (GraphCodeBERT-style where-the-value-comes-from, Scalpel DDG, or [PyFlow](https://arxiv.org/abs/2608.07026)'s IFDS): do this **last**, only if steps 1–6 plateau. GraphCoder's +6.06–6.23 is real but small, and the build cost is an order of magnitude higher.
9. **If you can switch representation: bytecode.** [CPyGraph](https://arxiv.org/abs/2609.25083): **91.40% precision / 100% recall** on 201 package-level programs, matching PyCG on its own benchmark, with exception-aware CFGs, block-level CDGs and interprocedural DDGs, and **typed coverage summaries for unresolved dynamic behavior**. Version-aware 3.10–3.14. [UNCERTAIN] offline build feasibility.

**Explicitly NOT recommended:** training a GNN to embed nodes and using cosine similarity for retrieval — unpublished for this task, and the shipped embeddings already demonstrate the failure mode.

### Q2. What localization accuracy is achievable with graph vs lexical vs dense retrieval, and what is the marginal value of each?

**File-level Acc@1 on SWE-bench Lite (LocAgent Table 4 — the only table with all families under one protocol):**

| Modality | Best result | Marginal value |
|---|---|---|
| **Lexical** (BM25) | **38.69** | Baseline. High-precision, low-recall shape. |
| **General dense** (E5-base-v2) | **49.64** | **+10.95 over lexical.** Biggest single retriever jump. |
| **Code-specific dense** (CodeRankEmbed-137M) | **52.55** | **+2.91 at file level**, but **+12.40 at function Acc@5** (51.82 vs 39.42). Use code embeddings only if localizing at function granularity. |
| **LLM prompting** (Agentless, GPT-4o) | **67.15** | **+14.60.** An LLM reading a repo tree beats any embedding model. |
| **Agentic loop** (OpenHands / SWE-agent, Claude-3.5) | **76.28–77.37** | **+9.1 to +10.2.** |
| **Graph + small LoRA model** (LocAgent-7B) | **70.80** | ≈ Agentless-GPT-4o, and *beats* SWE-agent-GPT-4o (57.30). Graph ≈ ~30B of parameters. |
| **Graph + 32B LoRA** (LocAgent-32B) | **75.91** | **+5.11 over the 7B.** |
| **Lexical anchor + structural expansion** (LARGER, fixed hparams) | **+11.8 Acc@5** | The pure structure effect, untuned. |
| **Language-server graph + semantic cards** (SemNav, **Gemma 4B**) | **82.67 Hit@10** (from 68.33) | **+14.34.** Best measured structural gain. |

**Marginal value, stated plainly:**

* **Sparse → dense: +10.95 (large).**
* **Dense → LLM-in-the-loop: +14.60 (larger).**
* **LLM → graph-augmented LLM: +5 to +14 depending on the graph (large and cheap).**
* **Code-specific vs general embedding: +2.9 at file level, +12.4 at function level — critically dependent on granularity.**
* **Learned node embeddings: no published evidence of positive marginal value.**

**And the ceiling that reframes everything:** with **oracle** localization, end-to-end success is **40.3% / 43.0% / 39.0%** ([2603.29067](https://arxiv.org/abs/2603.29067)). **The marginal value of localization beyond "get the right file" is close to zero; the marginal value of how you use the localized context is ~15 points** (Agentless oracle: 37.0% under a shared wrapper vs **51.0%** under a shared-builder oracle).

### Q3. What are the strongest reported graph-guided localization agents and their exact architectures?

Ranked by **strength of the reported localization result**; architecture in one line each:

1. **[SemNav](https://arxiv.org/abs/2609.31176)** — **on-demand Semantic Navigation Graph resolved through a language server** + issue-conditioned **semantic cards** + a persistent **Candidate Workspace**. **File Hit@10 82.67% with Gemma 4B**; −48.2% context load; resolution 44.00 → 52.33%.
2. **[LocAgent](https://arxiv.org/abs/2503.09089)** — persistent heterogeneous digraph; nodes {directory, file, class, function}; edges {contain, import, invoke, inherit}; 4-layer sparse index (ID → name dict → BM25 → chunk inverted index); 3 typed tools (SearchEntity / TraverseGraph / RetrieveEntity); reciprocal-rank consistency voting; LoRA SFT. **75.91 File Acc@1 / 92.70 Acc@5 (Qwen2.5-Coder-32B).**
3. **[KGCompass](https://arxiv.org/abs/2503.21710)** — repo-aware KG over issues / PRs / files / classes / functions; narrows to **20 functions**; **path-guided repair** walking KG entity paths. **56.0% function location / 58.3% repair**, $0.20; **89.7% of localized bugs require multi-hop traversal**.
4. **[LARGER](https://arxiv.org/abs/2605.16352)** — **lexically anchored active-set**: lexical match → graph anchor → **confidence-filtered** local expansion **inside the existing agent loop**; no external DB, no new tools. **+13.9 pts tuned / +11.8 pts fixed** LocBench File Acc@5.
5. **[CoSIL](https://arxiv.org/abs/2503.22424)** — **per-query dynamic** module call graph → function call graph; **LLM boolean pruner**; **Reflective Alignment** reformatting in a short context. **43.3% Top-1 Lite / 44.6% Verified**; **ER 0.33–1.00%**; $0.02–$0.34; **zero training**.
6. **[OrcaLoca](https://arxiv.org/abs/2502.00350)** — **priority-based action scheduling** + action decomposition with relevance scoring + **distance-aware context pruning**. **65.33% function match**; +6.33 pts downstream (ICML 2025).
7. **[FeatLens](https://arxiv.org/abs/2609.26480)** — **dynamically constructed task-specific seed graph** from a feature index + **semantic-structural reasoning with personalized PageRank**. Best DR@15 among sparse/dense/graph baselines (**0.501 DevEval / 0.460 EvoCodeBench**).
8. **[LingmaAgent / RepoUnderstander](https://arxiv.org/abs/2406.01422)** — hierarchical + function-call graph condensed top-down; **MCTS-guided exploration**. **+18.5% relative over SWE-agent** on Lite; 16.9% auto-resolution in production at Alibaba.
9. **[CodexGraph](https://arxiv.org/abs/2408.03910)** — repository as a **Neo4j graph database**; agent writes **Cypher**. The typed-query-vocabulary archetype.
10. **[A²Agent](https://arxiv.org/abs/2608.29831)** — not a graph architecture but an **RL objective over localization actions**: per-turn reward for *discovery and commitment*, action-level advantage grouping turns by exploration context. **4B model beats baselines up to 8× larger**; +1.58% F1 Verified, +8.55% Pro.

**The counter-example you must not ignore:** **[CodeScout](https://arxiv.org/abs/2603.17829)** reaches competitive-or-better results against **2–18× larger** models using **nothing but a standard Unix terminal** after RL. The graph is worth most when the model is frozen; it is worth less when the *search policy* is trained.

---

## 9. Concrete next actions for this theme (measurement-first, ordered)

1. **Day 1, 2 hours, no GPU:** verify the 0-byte file count and the 256-d embedding geometry against the actual `graphs/*.json` and `embeddings/*.npz`. Compute **`search_similar_code` recall@10/@50 at file and function level against the gold patch** on the 129 public dev tasks. **Publish the negative result if it is negative.** (Answers prior-doc Open Question #4, which nobody in the competition has publicly answered.)
2. **Day 1–2:** implement §3.1 Steps 0–2 (containment, import, inherit) in pure `ast`. These need **no third-party packages**, are deterministic, and add the three edge types every strong system has. Re-run the localization metric from (1).
3. **Day 2–3:** implement §3.3 async edge types. Re-run. If fastapi/httpx localization improves, that is a **directly publishable ablation** — "async-aware edges for repository localization" is not in the literature I found.
4. **Day 3:** evaluate SemNav's core claim on your own data — resolve relations **on demand with a language server** rather than statically. **Target: reproduce the direction of 68.33 → 82.67 at 4B scale.** Highest expected value per engineering hour in this theme.
5. **Day 4:** build the retrieval stack of §5.3 and **RRF** it. Log per-modality rank lists so the marginal value of each channel is measurable — that log *is* the paper's ablation table.
6. **Day 5:** implement the prompt-ordering rules of §6.3 (query top **and** bottom, evidence at the edges, structural compaction instead of full bodies) and measure the **wrapper effect** against a fixed localization output. **Highest-leverage unstudied lever: §2.2 shows it is worth up to 14 points, more than any localization improvement.**
7. **Reframe the paper** away from "graph-native Agentless" (bounded by 2603.29067) toward one of: **"how to package localized evidence for a 4-bit 31B under a 32k window"** (the wrapper effect), or **"repairing lossy symbol-level call graphs for localization, with async as a case study."** Both are unclaimed and both are measurable on the 129 public dev tasks with zero GPU.
8. **Before building any git-log memory module:** find and read *Historical Artifacts Do Not Measurably Improve Knowledge Graph-Augmented Issue Resolution* ([IEEE 11700062](https://ieeexplore.ieee.org/document/11700062)) — it directly contradicts [Repository Memory 2510.01003](https://arxiv.org/abs/2510.01003).

---

## Appendix A — Source index for this document

**Graph-guided localization:** [RepoGraph 2410.14684](https://arxiv.org/abs/2410.14684) (ICLR 2025) · [CodexGraph 2408.03910](https://arxiv.org/abs/2408.03910) · [GraphCoder 2406.07003](https://arxiv.org/abs/2406.07003) · [CodePlan 2309.12499](https://arxiv.org/abs/2309.12499) (⚠️ *not* 2403.18624 = PrimeVul) · [AutoCodeRover 2404.05427](https://arxiv.org/abs/2404.05427) · [LocAgent 2503.09089](https://arxiv.org/abs/2503.09089) · [CoSIL 2503.22424](https://arxiv.org/abs/2503.22424) · [CodeR 2406.01304](https://arxiv.org/abs/2406.01304) · [SWE-Fixer 2501.05040](https://arxiv.org/abs/2501.05040) · [Agentless 2407.01489](https://arxiv.org/abs/2407.01489) · [OrcaLoca 2502.00350](https://arxiv.org/abs/2502.00350) · [KGCompass 2503.21710](https://arxiv.org/abs/2503.21710) · [LingmaAgent 2406.01422](https://arxiv.org/abs/2406.01422) · [Repository Memory 2510.01003](https://arxiv.org/abs/2510.01003) · [Historical Artifacts (IEEE 11700062)](https://ieeexplore.ieee.org/document/11700062) · [Beyond Localization 2603.29067](https://arxiv.org/abs/2603.29067) · [SemNav 2609.31176](https://arxiv.org/abs/2609.31176) · [LARGER 2605.16352](https://arxiv.org/abs/2605.16352) · [FeatLens 2609.26480](https://arxiv.org/abs/2609.26480) · [A²Agent 2608.29831](https://arxiv.org/abs/2608.29831) · [CodeScout 2603.17829](https://arxiv.org/abs/2603.17829)

**Call-graph construction & repair:** [PyCG 2103.00587](https://arxiv.org/abs/2103.00587) · [Jarvis 2305.05949](https://arxiv.org/abs/2305.05949) · [CPyGraph 2609.25083](https://arxiv.org/abs/2609.25083) · [PyFlow 2608.07026](https://arxiv.org/abs/2608.07026) · [GRAPHIA ("Call Me Maybe") 2506.18191](https://arxiv.org/abs/2506.18191) · [Detecting Call Graph Unsoundness without Ground Truth 2604.00885](https://arxiv.org/abs/2604.00885) · [A Study of Call Graph Construction for JVM-Hosted Languages (IEEE TSE 2021)](https://www.computer.org/csdl/journal/ts/2021/12/08944149/1g6v82iimIM) · [Scalpel (EMSE 2024)](https://link.springer.com/article/10.1007/s10664-024-10475-3) · [PULL: Link Prediction for Edge-Incomplete Graphs (AAAI'25)](https://github.com/snudatalab/PULL)

**Retrieval & fusion:** [SPLADE 2107.05720](https://arxiv.org/abs/2107.05720) · [RRF (SIGIR 2009)](https://dl.acm.org/doi/10.1145/1571941.1572114) · [CoIR 2407.02883](https://arxiv.org/abs/2407.02883) · [CodeRAG-Bench 2406.14497](https://arxiv.org/abs/2406.14497) · [CodeRankEmbed / CoRNStack 2412.01007](https://arxiv.org/abs/2412.01007) (ICLR 2025) · [CORE-Bench 2606.11864](https://arxiv.org/abs/2606.11864) (EMNLP 2026) · [feature-location-benchmark](https://github.com/philippmelikidis/feature-location-benchmark) · [Citation-Grounded Code Comprehension 2512.12117](https://arxiv.org/abs/2512.12117) · [Not All RAGs Are Created Equal (FSE 2026)](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/159/Not-All-RAGs-Are-Created-Equal-A-Component-Wise-Empirical-Study-for-Software-Enginee)

**Long context & code:** [Lost in the Middle 2307.03172](https://arxiv.org/abs/2307.03172) (TACL 2023) · [CrossCodeEval 2310.11248](https://arxiv.org/abs/2310.11248) · [RepoBench 2306.03091](https://arxiv.org/abs/2306.03091) · [OctoLong 2608.05141](https://arxiv.org/abs/2608.05141)

**Embeddings & structure:** [code2vec 1803.09473](https://arxiv.org/abs/1803.09473) · [code2seq 1808.01400](https://arxiv.org/abs/1808.01400) · [GraphCodeBERT 2009.08366](https://arxiv.org/abs/2009.08366) · [Aider repo map](https://aider.chat/docs/repomap.html)

## Appendix B — Open questions and [UNCERTAIN] flags raised by this pass

1. **LocAgent §5.6 ablation table unread** — the contribution of TraverseGraph, the 4-layer index and consistency voting is not verified here. Do not cite LocAgent ablations without opening §5.6.
2. **RepoGraph per-framework wall-clock** (2–3 h procedural, up to ~10 h agent) comes from the prior doc, not re-verified. The 32.8% and "four systems" claims **are** primary-verified.
3. **SemNav's baseline of 68.33% File Hit@10** — the model and configuration for that baseline were not read (only the abstract). The Gemma-4B attribution is from the abstract.
4. **CORE-Bench BM25 baseline numbers** — the baseline list is described in §2.2 and the setup mentions a "Lexical baseline," but the numeric BM25 row was not in the returned payload. Do not cite a specific BM25 NDCG@10 for CORE-Bench.
5. **GraphCoder is a code-*completion* benchmark**, not SWE-bench. The +6.06/+6.23 numbers are EM and identifier-match on completion and are **not** transferable as localization deltas.
6. **"Historical Artifacts Do Not Measurably Improve KG-Augmented Issue Resolution"** — abstract not obtained, numbers unknown. It is the only direct counter-evidence to Repository Memory.
7. **Scalpel's canonical citation** — EMSE-2024 Springer link known, DOI/volume not verified.
8. **"Context rot"** / non-linear degradation below the context window — surfaced (2609.22101) but **not opened**. Do not cite the claim.
9. **No primary source found** for the claim that 128–768-d *learned graph node embeddings* beat lexical baselines for repository localization. Reported as a genuine gap rather than a fact.
10. **KGCompass 58.3%** is under its own protocol; the 2603.29067 harness reports its baseline at 29.3%. **Do not put KGCompass's 58.3% in the same column as Agentless's 32.00%.**

*End of document. Theme 2 — code graphs, repository-level retrieval, and localization.*

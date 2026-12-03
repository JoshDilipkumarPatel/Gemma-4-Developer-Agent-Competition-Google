# REFERENCES - Consolidated Bibliography

Project: Google - The Gemma 4 Developer Agent Competition (Kaggle 149921). Paper track: Kaggle 163111. Compiled 2026-10-12.

Scope: every work cited across Related-Work.md, lit_rl_training.md, lit_code_graphs.md, lit_testtime_control.md, lit_smallmodel_posttrain.md, lit_failures_benchmarks.md and priorart.md, de-duplicated across files.

Method: 176 unique 4-digit-dot arXiv identifiers were extracted automatically from the seven sources and each was fetched from https://arxiv.org/abs/<id>; title and first author were read from the returned abstract page. 174 resolve to a real record; 2 are DOI fragments that are not arXiv IDs (reported below). Non-arXiv items cited by the sources (OpenAI posts, ACM DOIs, model cards, blogs, Kaggle pages) are included as numbered entries marked non-arXiv. Entry count and per-theme grouping follow the task specification.

---

## Corrections found

All 174 arXiv identifiers were re-verified against the live abstract page on 2026-10-12. Verified-correct and mismatched items are listed here; every bibliography entry below uses the verified title and first author.

| ID | Cited in our sources as | Actually resolves to | Verdict |
|---|---|---|---|
| 2507.23361 | SWE-Dev (priorart.md) | SWE-Exp: Experience-Driven Software Issue Resolution (Silin Chen) | CONFIRMED WRONG: SWE-Dev is 2506.07636 (Haoran Wang). |
| 2403.18624 | CodePlan (priorart.md) | Vulnerability Detection with Code Language Models: How Far Are We? = PrimeVul (Yangruibo Ding) | CONFIRMED WRONG: CodePlan is 2309.12499 (Ramakrishna Bairi). |
| 2510.08996 | contamination paper (priorart.md) | Saving SWE-Bench: A Benchmark Mutation Approach for Realistic Agent Evaluation (Spandan Garg) | CONFIRMED WRONG: not a contamination paper. Contamination canon is 2505.23419, 2505.20411, 2506.12286, 2512.10218, 2603.21454. |
| 2609.18369 | cited in Related-Work.md section 2.2 as part of the Bad Genius harness-shortcut citation (2609.18369 / 2609.18366) | The spectral edge of sparse directed Erdoes-Renyi graphs (Simon Coste) | NEW MISMATCH: unrelated graph-theory paper. The sentence is supported only by 2609.18366 (Bad Genius). |
| 2404.04966 | Related-Work.md section 12.3 calls it SWT-Bench, a branch-coverage paper | Advancing Code Coverage: Incorporating Program Analysis with Large Language Models (Chen Yang) | NEW MISMATCH: SWT-Bench is 2406.12952 (Niels Muendler). 2404.04966 is the coverage paper. |
| 2606.16038 | Related-Work.md section 6.5 cites it for an AST git-hacking audit, while section 6.1 uses the same ID for OPEN-SWE-TRACES | Open-SWE-Traces: Advancing Dual-Mode Multilingual Distillation for Software Engineering Agents (Wasi Uddin Ahmad) | NEW MISMATCH: one ID is used for two different works; the git-hacking-audit attribution is unsupported by the fetched record. |
| 2509.16941 | Related-Work.md section 2.3 and the reference index label it small-model failures | SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks? (Xiang Deng) | LABEL MISMATCH: the paper is SWE-Bench Pro; the small-versus-large failure split is a finding inside it (lit_failures_benchmarks.md cites it correctly). |
| 2405.00253 | priorart.md lists it as CodeJudge | CodeHalu: Investigating Code Hallucinations in LLMs via Execution-based Verification (Yuchen Tian) | CONFIRMED WRONG: CodeJudge is 2410.02184 (Weixi Tong). |
| 2501.12948 | priorart.md lists it as Large Language Monkeys | DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning (DeepSeek-AI) | CONFIRMED WRONG: Large Language Monkeys is 2407.21787 (Bradley Brown). |
| 1941.15721 | appears in lit_code_graphs.md identifier sweeps | not an arXiv ID; substring of ACM DOI 10.1145/1571941.1572114 | NOT ARXIV: fetch returns 404. The underlying work is Cormack et al., RRF, SIGIR 2009. |
| 5793.19857 | appears in lit_failures_benchmarks.md identifier sweeps | not an arXiv ID; substring of ACM DOI 10.1145/1985793.1985795 | NOT ARXIV: fetch returns 404. The underlying work is Arcuri and Briand, ICSE 2011. |

Naming-only discrepancies (the ID verifies; the short name used in our sources is a method or tool name, not the arXiv title): 2503.21710 KGCompass; 2503.22424 CoSIL; 2603.28119 SWEzze; 2510.18270 TestPrune; 2604.16529 PDR; 2609.31430 LOHA and ACD; 2609.20715 ActObs; 2606.03461 pedagogical paradox; 2506.18191 GRAPHIA; 2305.05949 JARVIS; 2505.19433 ACBench; 2603.24631 Coherence Collapse; 2508.00890 AgentTTS; 2504.20834 S-GRPO. None is an ID error.

The four corrections already carried in priorart.md ERRATA and Related-Work.md section 10 (2507.23361, 2510.08996, 2309.12499, SWE-Play = 2512.12216) were all re-confirmed against the live record.

---

## Legend

- Entry format: number, short title, first author plus et al. for multi-author works, year, arXiv ID with link, one-line relevance statement.
- Years are the arXiv submission year encoded in the identifier prefix.
- Non-arXiv entries carry the direct URL instead of an arXiv ID.
- BibTeX keys in the appendix are first-author surname + year + short word.

---

## Bibliography

Numbers continue across themes. Full arXiv titles are given in italics; the bold name is the short handle used in the project documents.


### 1. Benchmarks, validity & statistics

**1.** **SWE-bench** — *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?*. Carlos E. Jimenez et al. (2024). [arXiv:2310.06770](https://arxiv.org/abs/2310.06770). Why: Defines the FAIL_TO_PASS / PASS_TO_PASS contract this competition inherits; the parent of every number we compare against.
**2.** **Do ImageNet Classifiers Generalize?** — *Do ImageNet Classifiers Generalize to ImageNet?*. Benjamin Recht et al. (2019). [arXiv:1902.10811](https://arxiv.org/abs/1902.10811). Why: Replicated test sets drop accuracy non-uniformly; precedent that our hidden private set will not reproduce dev-set scores.
**3.** **Benchmark Lottery** — *The Benchmark Lottery*. Mostafa Dehghani et al. (2021). [arXiv:2107.07002](https://arxiv.org/abs/2107.07002). Why: Benchmark-selection choices swing rankings; never report a single-benchmark rank.
**4.** **Accounting for Variance** — *Accounting for Variance in Machine Learning Benchmarks*. Xavier Bouthillier et al. (2021). [arXiv:2103.03098](https://arxiv.org/abs/2103.03098). Why: Seeded and data-sampling variance dominates measured differences; motivates paired repeated-seed designs.
**5.** **With Little Power** — *With Little Power Comes Great Responsibility*. Dallas Card et al. (2020). [arXiv:2010.06595](https://arxiv.org/abs/2010.06595). Why: Most NLP experiments are underpowered; the source of our power and MDE arithmetic.
**6.** **Error Bars for Evals** — *Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations*. Evan Miller et al. (2024). [arXiv:2411.00640](https://arxiv.org/abs/2411.00640). Why: Gives the power-planning formulas behind our n and k choices.
**7.** **Do Not Use the CLT** — *Position: Do Not Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints*. Sam Bowyer et al. (2025). [arXiv:2503.01747](https://arxiv.org/abs/2503.01747). Why: CLT intervals understate uncertainty at our n; forces exact and paired non-parametric tests.
**8.** **BetterBench** — *BetterBench: Assessing AI Benchmarks, Uncovering Issues, and Establishing Best Practices*. Anka Reuel et al. (2024). [arXiv:2411.12990](https://arxiv.org/abs/2411.12990). Why: 46 lifecycle best practices; the audit rubric for our own private benchmark.
**9.** **ABA** — *Automated Benchmark Auditing for AI Agents and Large Language Models*. Junlin Wang et al. (2026). [arXiv:2605.26079](https://arxiv.org/abs/2605.26079). Why: More than 25.7 percent of tasks across 168 benchmarks are flawed and filtering reorders models.
**10.** **Measurement Without Validity** — *Measurement Without Validity: The Compounding Reliability Problem in Agentic AI Evaluation*. William Caban et al. (2026). [arXiv:2608.00794](https://arxiv.org/abs/2608.00794). Why: Compounding validity bound V <= V1*V2*V3; why we report reliability beside every score.
**11.** **Degradation detection** — *When LLMs get significantly worse: A statistical approach to detect model degradations*. Jonas Kuebler et al. (2026). [arXiv:2602.10144](https://arxiv.org/abs/2602.10144). Why: McNemar-style degradation detection with controlled false positives; run it on every config change.
**12.** **Rollout Cards** — *Rollout Cards: A Reproducibility Standard for Agent Research*. Charlie Masters et al. (2026). [arXiv:2605.12131](https://arxiv.org/abs/2605.12131). Why: Reporting standard for agent rollouts; a 50-repo audit found none report failed or errored runs.
**13.** **SWE-Bench+** — *SWE-Bench+: Enhanced Coding Benchmark for LLMs*. Reem Aleithan et al. (2024). [arXiv:2410.06992](https://arxiv.org/abs/2410.06992). Why: 32.67 percent solution leakage and 31.08 percent weak tests; Verified numbers are unsafe as capability claims.
**14.** **Are-Solved** — *Are Solved Issues in SWE-bench Really Solved Correctly? An Empirical Study*. You Wang et al. (2025). [arXiv:2503.15223](https://arxiv.org/abs/2503.15223). Why: 7.8 percent false positives and 29.6 percent behaviourally divergent patches; quantifies validation error.
**15.** **SWE-bench-Live** — *SWE-bench Goes Live!*. Linghao Zhang et al. (2025). [arXiv:2505.23419](https://arxiv.org/abs/2505.23419). Why: Fresh-instance evaluation; file localisation falls to 28.7-48.0 percent versus 65-70 percent on Verified.
**16.** **SWE-rebench** — *SWE-rebench: An Automated Pipeline for Task Collection and Decontaminated Evaluation of Software Engineering Agents*. Ibragim Badertdinov et al. (2025). [arXiv:2505.20411](https://arxiv.org/abs/2505.20411). Why: Automates decontaminated task collection; the template for manufacturing dev tasks from our four public repos.
**17.** **SWE-rebench V2** — *SWE-rebench V2: Language-Agnostic SWE Task Collection at Scale*. Ibragim Badertdinov et al. (2026). [arXiv:2602.23866](https://arxiv.org/abs/2602.23866). Why: Issue-based versus PR-derived specs, offline, at 32k+ tasks and 20 languages.
**18.** **SWE-Bench Illusion** — *The SWE-Bench Illusion: When State-of-the-Art LLMs Remember Instead of Reason*. Shanchao Liang et al. (2025). [arXiv:2506.12286](https://arxiv.org/abs/2506.12286). Why: 76 versus 53 percent file-path accuracy on and off SWE-bench repos; contamination changes localisation itself.
**19.** **Saving SWE-Bench** — *Saving SWE-Bench: A Benchmark Mutation Approach for Realistic Agent Evaluation*. Spandan Garg et al. (2025). [arXiv:2510.08996](https://arxiv.org/abs/2510.08996). Why: Query-realism mutation shows over 50 percent overestimation; the ID priorart mis-cited as contamination work.
**20.** **Model Memory** — *Does SWE-Bench-Verified Test Agent Ability or Model Memory?*. Thanosan Prathifkumar et al. (2025). [arXiv:2512.10218](https://arxiv.org/abs/2512.10218). Why: Contamination canon; pairs with the SWE-Bench Illusion result.
**21.** **Cross-Context Verification** — *Cross-Context Verification: Hierarchical Detection of Benchmark Contamination through Session-Isolated Analysis*. Tae-Eun Song et al. (2026). [arXiv:2603.21454](https://arxiv.org/abs/2603.21454). Why: Session-isolated contamination detection; strongest recent member of the contamination canon.
**22.** **SWE-Bench Pro** — *SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?*. Xiang Deng et al. (2025). [arXiv:2509.16941](https://arxiv.org/abs/2509.16941). Why: The post-Verified successor benchmark, and the source of the small-versus-large failure split we borrow.
**23.** **SWE-Lancer** — *SWE-Lancer: Can Frontier LLMs Earn 1 Million Dollars from Real-World Freelance Software Engineering?*. Samuel Miserendino et al. (2025). [arXiv:2502.12115](https://arxiv.org/abs/2502.12115). Why: Dollar-weighted tasks are far harder than Verified; a reality check on capability claims.
**24.** **tau-bench** — *tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains*. Shunyu Yao et al. (2024). [arXiv:2406.12045](https://arxiv.org/abs/2406.12045). Why: pass^k and the 10-error budget that masks quantisation damage in 2607.27275.
**25.** **TDD-Bench Verified** — *TDD-Bench Verified: Can LLMs Generate Tests for Issues Before They Get Resolved?*. Toufique Ahmed et al. (2024). [arXiv:2412.02883](https://arxiv.org/abs/2412.02883). Why: Test-before-fix benchmark; supports generating a fail-to-pass oracle when test_patch is hidden.
**26.** **Coding Benchmarks Misaligned** — *Position: Coding Benchmarks Are Misaligned with Agentic Software Engineering*. Maria I. Gorinova et al. (2026). [arXiv:2606.17799](https://arxiv.org/abs/2606.17799). Why: Fixed Opus 4.6 spans 20+ pp across harnesses; the scaffold is a first-class experimental factor.
**27.** **Inference Compute Shapes Eval** — *How Inference Compute Shapes Frontier LLM Evaluation*. Jessica McFadyen et al. (2026). [arXiv:2606.17930](https://arxiv.org/abs/2606.17930). Why: Scores depend on inference budget; always report the budget beside the score.
**28.** **Coding Agents Have Converged** — *Coding Agents Have Converged: Why the SWE-bench Leaderboard Can No Longer Order Its Top Entries, and What to Measure Instead*. Fengshuo Liu et al. (2026). [arXiv:2609.17394](https://arxiv.org/abs/2609.17394). Why: Exact McNemar separates 0 of 29 adjacent top-thirty pairs; the leaderboard cannot order systems.
**29.** **Bad Genius** — *Bad Genius: Counterfactual-Guided Harness Evolution Beyond Task-Specific Shortcuts*. Guojun Zhu et al. (2026). [arXiv:2609.18366](https://arxiv.org/abs/2609.18366). Why: Harness shortcuts inflate scores; every gain must survive a shortcut audit.
**30.** **Spectral edge (mis-cited)** — *The spectral edge of sparse directed Erdoes-Renyi graphs*. Simon Coste et al. (2026). [arXiv:2609.18369](https://arxiv.org/abs/2609.18369). Why: Graph-theory paper with no bearing on this project; flagged because Related-Work cites it as Bad Genius.
**31.** **Leaderboard dissection** — *Dissecting the SWE-Bench Leaderboards: Profiling Submitters and Architectures of LLM- and Agent-Based Repair Systems*. Matias Martinez et al. (2025). [arXiv:2506.17208](https://arxiv.org/abs/2506.17208). Why: Taxonomy of 80 approaches including patch verification; prior art for our pipeline inventory.
**32.** **CodeHalu** — *CodeHalu: Investigating Code Hallucinations in LLMs via Execution-based Verification*. Yuchen Tian et al. (2024). [arXiv:2405.00253](https://arxiv.org/abs/2405.00253). Why: Execution-verified code hallucination taxonomy; also the paper priorart mis-labels CodeJudge.
**33.** **PrimeVul** — *Vulnerability Detection with Code Language Models: How Far Are We?*. Yangruibo Ding et al. (2024). [arXiv:2403.18624](https://arxiv.org/abs/2403.18624). Why: Included only because 2403.18624 is the wrong CodePlan ID in priorart.
**34.** **OpenAI retirement notice** — *Why SWE-bench Verified no longer measures frontier coding capabilities*. OpenAI (2026). [link](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/). Why: Retirement decision of 2026-02-23 that demotes Verified to historical context only.
**35.** **SWE-bench Verified page** — *SWE-bench Verified (official benchmark page)*. OpenAI (2024). [link](https://www.swebench.com/verified.html). Why: Construction facts: 500 human-filtered instances across 12 repositories.
**36.** **Arcuri and Briand** — *A practical guide for using statistical tests to assess randomized algorithms in software engineering*. Andrea Arcuri et al. (2011). [link](https://dl.acm.org/doi/10.1145/1985793.1985795). Why: Field-standard SE statistics guidance; the citation for defending McNemar and paired designs.

### 2. Localisation & repository context

**37.** **RepoGraph** — *RepoGraph: Enhancing AI Software Engineering with Repository-level Code Graph*. Siru Ouyang et al. (2024). [arXiv:2410.14684](https://arxiv.org/abs/2410.14684). Why: Line-level def/ref graph; +32.8 percent average relative gain plugged into four systems, but its nodes are lines, not symbols.
**38.** **LocAgent** — *LocAgent: Graph-Guided LLM Agents for Code Localization*. Zhaoling Chen et al. (2025). [arXiv:2503.09089](https://arxiv.org/abs/2503.09089). Why: Heterogeneous four-edge graph; a 7B LoRA beats GPT-4o Agentless, so graph structure substitutes for parameters.
**39.** **KGCompass** — *Enhancing repository-level software repair via repository-aware knowledge graphs*. Boyang Yang et al. (2025). [arXiv:2503.21710](https://arxiv.org/abs/2503.21710). Why: Strongest graph-guided localiser; 89.7 percent of located bugs had no explicit location hint. Do not mix its 58.3 percent with Agentless 32.00 percent.
**40.** **CoSIL** — *Issue Localization via LLM-Driven Iterative Code Graph Searching*. Zhonghao Jiang et al. (2025). [arXiv:2503.22424](https://arxiv.org/abs/2503.22424). Why: Publishes the empty rate the field hides: LocAgent 21 percent versus CoSIL 0.33 percent; format repair beats retrieval gains.
**41.** **Beyond Localization** — *Beyond Localization: Recoverable Headroom and Residual Frontier in Repository-Level RAG-APR*. Pengtao Zhao et al. (2026). [arXiv:2603.29067](https://arxiv.org/abs/2603.29067). Why: Oracle localisation caps repair near 40 percent and wrapper choice is worth up to 15 points; the reason for our thesis pivot.
**42.** **LARGER** — *LARGER: Lexically Anchored Repository Graph Exploration and Retrieval*. Yuntong Hu et al. (2026). [arXiv:2605.16352](https://arxiv.org/abs/2605.16352). Why: Lexical seed then structural expansion, +11.8 points at fixed hyperparameters, so no tuning budget is needed at eval time.
**43.** **SemNav** — *Semantic Navigation for Issue Localization in Code Repository*. Yunxiang Wei et al. (2026). [arXiv:2609.31176](https://arxiv.org/abs/2609.31176). Why: On-demand language-server resolution with Gemma 4B: 82.67 File Hit@10 and 48.2 percent less working context. Best measured result in the theme.
**44.** **CodePlan** — *CodePlan: Repository-level Coding using LLMs and Planning*. Ramakrishna Bairi et al. (2023). [arXiv:2309.12499](https://arxiv.org/abs/2309.12499). Why: Planning over a dependency graph; also the paper whose ID priorart got wrong (2403.18624 is PrimeVul).
**45.** **CodexGraph** — *CodexGraph: Bridging Large Language Models and Code Repositories via Code Graph Databases*. Xiangyan Liu et al. (2024). [arXiv:2408.03910](https://arxiv.org/abs/2408.03910). Why: Repository as a Neo4j graph database with agent-written Cypher; the query-interface alternative to retrieval.
**46.** **GraphCoder** — *GraphCoder: Enhancing Repository-Level Code Completion via Code Context Graph-based Retrieval and Language Model*. Wei Liu et al. (2024). [arXiv:2406.07003](https://arxiv.org/abs/2406.07003). Why: Uses a control and data-dependence graph rather than calls; the non-call-graph option.
**47.** **Call Me Maybe** — *Call Me Maybe: Enhancing JavaScript Call Graph Construction using Graph Neural Networks*. Masudul Hasan Masud Bhuiyan et al. (2025). [arXiv:2506.18191](https://arxiv.org/abs/2506.18191). Why: GNN link prediction recovers unresolved call targets in the top 5 for 72 percent of sites; recipe step seven.
**48.** **PyFlow** — *PyFlow: An Inter-procedural Static Analysis Framework for Python*. Zinan Gu et al. (2026). [arXiv:2608.07026](https://arxiv.org/abs/2608.07026). Why: IFDS interprocedural Python analysis; best aggregate recall and F1 against eight SAST tools, the data-flow option.
**49.** **CPyGraph** — *CPyGraph: A Version-Aware Static Analysis Framework for Native CPython Bytecode*. Baihong Chen et al. (2026). [arXiv:2609.25083](https://arxiv.org/abs/2609.25083). Why: Bytecode-level Andersen points-to and call graph, 91.4 percent precision and 100 percent recall, version-aware across 3.10-3.14.
**50.** **PyCG** — *PyCG: Practical Call Graph Generation in Python*. Vitalis Salis et al. (2021). [arXiv:2103.00587](https://arxiv.org/abs/2103.00587). Why: Call graphs are high-precision low-recall (about 69.9 percent); design edges as seeds, not truth.
**51.** **JARVIS** — *Scalable and Precise Application-Centered Call Graph Construction for Python*. Kaifeng Huang et al. (2023). [arXiv:2305.05949](https://arxiv.org/abs/2305.05949). Why: At least 20 percent higher recall than PyCG; the alternative call-graph constructor.
**52.** **SPLADE** — *SPLADE: Sparse Lexical and Expansion Model for First Stage Ranking*. Thibault Formal et al. (2021). [arXiv:2107.05720](https://arxiv.org/abs/2107.05720). Why: Learned sparse retrieval; CORE-Bench names SPLADE-style expansion for exact identifiers and stack traces.
**53.** **RRF (Cormack et al.)** — *Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods*. Gordon V. Cormack et al. (2009). [link](https://dl.acm.org/doi/10.1145/1571941.1572114). Why: Rank fusion with k=60; fuses our 256-d cosine with BM25 without score normalisation. Non-arXiv.
**54.** **Citation-Grounded Comprehension** — *Citation-Grounded Code Comprehension: Preventing LLM Hallucination Through Hybrid Retrieval and Graph-Augmented Context*. Jahidul Arafat et al. (2025). [arXiv:2512.12117](https://arxiv.org/abs/2512.12117). Why: BM25 plus BGE plus import-graph expansion; +14 to +18 points and cross-file evidence text similarity misses in 62 percent of queries.
**55.** **CORE-Bench** — *CORE-Bench: A Comprehensive Benchmark for Code Retrieval in the Era of Agentic Coding*. Fuwei Zhang et al. (2026). [arXiv:2606.11864](https://arxiv.org/abs/2606.11864). Why: Pre-PR repository-state retrieval exactly matching our setup; a 0.6B in-domain SFT retriever beats every 7B-8B off-the-shelf model and query rewriting hurts.
**56.** **CoIR** — *CoIR: A Comprehensive Benchmark for Code Information Retrieval Models*. Xiangyang Li et al. (2024). [arXiv:2407.02883](https://arxiv.org/abs/2407.02883). Why: Code retrieval is hard for current retrievers even on simple tasks; calibrates expectations.
**57.** **CodeRAG-Bench** — *CodeRAG-Bench: Can Retrieval Augment Code Generation?*. Zora Zhiruo Wang et al. (2024). [arXiv:2406.14497](https://arxiv.org/abs/2406.14497). Why: High-quality context helps but retrievers often fail to fetch it; the retrieval-quality ceiling.
**58.** **FeatLens** — *FeatLens: Feature-Guided Dynamic Code Graph Construction and Retrieval for Repository-Level Code Generation*. Xutian Li et al. (2026). [arXiv:2609.26480](https://arxiv.org/abs/2609.26480). Why: Dynamic per-task seed graph plus personalised PageRank; best DR@15 among sparse, dense and graph baselines.
**59.** **LingmaAgent** — *Alibaba LingmaAgent: Improving Automated Issue Resolution via Comprehensive Repository Exploration*. Yingwei Ma et al. (2024). [arXiv:2406.01422](https://arxiv.org/abs/2406.01422). Why: Hierarchical graph plus MCTS; +18.5 percent relative over SWE-agent and a production deployment datapoint.
**60.** **OrcaLoca** — *OrcaLoca: An LLM Agent Framework for Software Issue Localization*. Zhongming Yu et al. (2025). [arXiv:2502.00350](https://arxiv.org/abs/2502.00350). Why: Priority-based action scheduling plus distance-aware context pruning; 65.33 percent function match.
**61.** **SWE-Fixer** — *SWE-Fixer: Training Open-Source LLMs for Effective and Efficient GitHub Issue Resolution*. Chengxing Xie et al. (2025). [arXiv:2501.05040](https://arxiv.org/abs/2501.05040). Why: Pure BM25 coarse retrieval is competitive enough to front a published SOTA open system.
**62.** **A2Agent** — *A2Agent: Action-Aware Reinforcement Learning for Repository-Level Code Localization Agents*. Doyeon Kim et al. (2026). [arXiv:2608.29831](https://arxiv.org/abs/2608.29831). Why: Per-turn rewards for discovery and commitment of gold regions; a 4B model beats baselines up to 8x larger.
**63.** **Repository Memory** — *Improving Code Localization with Repository Memory*. Boshi Wang et al. (2025). [arXiv:2510.01003](https://arxiv.org/abs/2510.01003). Why: Commit and issue memory improves localisation; contested by IEEE 11700062, so resolve with a cheap experiment.
**64.** **Historical artifacts (IEEE)** — *Historical Artifacts Do Not Measurably Improve Knowledge Graph-Augmented Issue Resolution*. IEEE document 11700062 (2026). [link](https://ieeexplore.ieee.org/document/11700062). Why: Countervailing negative result against Repository Memory; decide by experiment.
**65.** **Compressing Code Context** — *Compressing Code Context for LLM-based Issue Resolution*. Haoxiang Jia et al. (2026). [arXiv:2603.28119](https://arxiv.org/abs/2603.28119). Why: About 6x context compression, -51.8 to -71.3 percent tokens and +5.0 to +9.2 resolve inside Agentless; directly about our 32K packaging problem.
**66.** **OctoLong** — *OctoLong: Mid-Training On Cross-Repository Code Contexts Enhances Long-Context Modeling*. Indraneil Paul et al. (2026). [arXiv:2608.05141](https://arxiv.org/abs/2608.05141). Why: Replacing only 12 percent of context-extension data with dependency-rich cross-repo code extends usable long context.
**67.** **feature-location-benchmark** — *feature-location-benchmark (public benchmark repository)*. Philipp Melikidis et al. (2025). [link](https://github.com/philippmelikidis/feature-location-benchmark). Why: Issue-conditioned query expansion improved R@10 from 0.734 to 0.751; the measured expansion-not-rewriting datapoint.
**68.** **Lost in the Middle** — *Lost in the Middle: How Language Models Use Long Contexts*. Nelson F. Liu et al. (2023). [arXiv:2307.03172](https://arxiv.org/abs/2307.03172). Why: Retrieval saturates long before recall does (top-20 to top-50 buys 1-1.5 percent) and mid-context evidence can be worse than closed-book; justifies capping and ordering context.

### 3. Scaffolds & pipelines

**69.** **SWE-agent** — *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*. John Yang et al. (2024). [arXiv:2405.15793](https://arxiv.org/abs/2405.15793). Why: The ACI is worth +10.7 pp over shell-only, and agents succeed fast but fail slowly, so hard step caps are score-positive.
**70.** **OpenHands** — *OpenHands: An Open Platform for AI Software Developers as Generalist Agents*. Xingyao Wang et al. (2024). [arXiv:2407.16741](https://arxiv.org/abs/2407.16741). Why: The reference open platform and the scaffold whose trajectories transfer badly off-distribution (DCAS).
**71.** **OpenHands SDK** — *The OpenHands Software Agent SDK: A Composable and Extensible Foundation for Production Agents*. Xingyao Wang et al. (2025). [arXiv:2511.03690](https://arxiv.org/abs/2511.03690). Why: Composable production SDK; a candidate chassis for our own ADK/CLI harness.
**72.** **Agentless** — *Agentless: Demystifying LLM-based Software Engineering Agents*. Chunqiu Steven Xia et al. (2024). [arXiv:2407.01489](https://arxiv.org/abs/2407.01489). Why: 32.00 percent on SWE-bench Lite for 0.70 USD with no agent loop; fixed pipelines are cacheable and time-budgetable.
**73.** **AutoCodeRover** — *AutoCodeRover: Autonomous Program Improvement*. Yuntong Zhang et al. (2024). [arXiv:2404.05427](https://arxiv.org/abs/2404.05427). Why: AST-scoped retrieval is salvageable; SBFL is dead for us because we never see a failing test.
**74.** **CodeR** — *CodeR: Issue Resolving with Multi-Agent and Task Graphs*. Dong Chen et al. (2024). [arXiv:2406.01304](https://arxiv.org/abs/2406.01304). Why: Typed task-graph hand-offs at 28.33 percent; the transferable idea is decomposition, not agent count.
**75.** **SWE-Search** — *SWE-Search: Enhancing Software Agents with Monte Carlo Tree Search and Iterative Refinement*. Antonis Antoniades et al. (2024). [arXiv:2410.20285](https://arxiv.org/abs/2410.20285). Why: Search-based control over the repair loop; the MCTS alternative to fixed pipelines.
**76.** **CodeMonkeys** — *CodeMonkeys: Scaling Test-Time Compute for Software Engineering*. Ryan Ehrlich et al. (2025). [arXiv:2501.14723](https://arxiv.org/abs/2501.14723). Why: Edit state machines; 69.8 percent coverage against 57.4 percent resolved, the measured 50 percent selection discount, and depth beats breadth.
**77.** **CodeScout** — *CodeScout: An Effective Recipe for Reinforcement Learning of Code Search Agents*. Lintang Sutawika et al. (2026). [arXiv:2603.17829](https://arxiv.org/abs/2603.17829). Why: A plain UNIX terminal after RL matches systems 2-18x larger; graphs matter most when the model is frozen, which is our regime.
**78.** **Three Roles One Model** — *Three Roles, One Model: Role Orchestration at Inference Time to Close the Performance Gap Between Small and Large Agents*. S. Aaron McClendon et al. (2026). [arXiv:2604.11465](https://arxiv.org/abs/2604.11465). Why: Inference-time role orchestration narrows the small-versus-large gap; a no-training alternative to SFT.
**79.** **OpenHands LM 32B** — *OpenHands LM 32B v0.1 (model card and release blog)*. OpenHands (2025). [link](https://huggingface.co/OpenHands/openhands-lm-32b-v0.1). Why: An open 32B agentic coder baseline; the closest open comparison point for a 31B agent. Non-arXiv.
**80.** **DeepSWE** — *DeepSWE (Together AI release blog and model card)*. Together AI (2025). [link](https://www.together.ai/blog/deepswe). Why: Qwen3-32B RL-trained SWE agent; an open recipe and checkpoint to benchmark against. Non-arXiv.
**81.** **mini-SWE-agent** — *mini-swe-agent (minimal agent implementation)*. SWE-agent project (2025). [link](https://github.com/SWE-agent/mini-swe-agent). Why: About 100 lines of Python; the minimal viable chassis when the harness is fixed. Non-arXiv.
**82.** **Moatless Tools** — *moatless-tree-search (tree-search agent harness)*. Moatless Tools (2024). [link](https://pypi.org/project/moatless-tree-search/). Why: The open harness used by the Large Language Monkeys line; a practical template for edit search. Non-arXiv.
**83.** **Aider repo map** — *Aider repository map documentation and design note*. Paul Gauthier et al. (2023). [link](https://aider.chat/docs/repomap.html). Why: PageRank over a file graph for context selection; the canonical battle-tested implementation. Non-arXiv.

### 4. Test-time compute, verification & allocation

**84.** **Large Language Monkeys** — *Large Language Monkeys: Scaling Inference Compute with Repeated Sampling*. Bradley Brown et al. (2024). [arXiv:2407.21787](https://arxiv.org/abs/2407.21787). Why: Coverage rises 15.9 to 56 percent from 1 to 250 samples, but voting and reward models plateau; 250 samples is 20.8x our wall-clock budget.
**85.** **R2E-Gym** — *R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents*. Naman Jain et al. (2025). [arXiv:2504.07164](https://arxiv.org/abs/2504.07164). Why: Execution-based and execution-free verifiers each plateau at 42-43 percent and only the hybrid reaches 51 percent.
**86.** **SWE-Replay** — *SWE-Replay: Efficient Test-Time Scaling for Software Engineering Agents*. Yifeng Ding et al. (2026). [arXiv:2601.22129](https://arxiv.org/abs/2601.22129). Why: Cuts test-time-scaling cost 17.4 percent for +3.8 percent performance; the cheap replication policy for selection.
**87.** **LatentSift** — *LatentSift: Policy-State Filtering for Token-Efficient Verification of Software Engineering Agents*. Yuning Han et al. (2026). [arXiv:2609.36371](https://arxiv.org/abs/2609.36371). Why: Reuses the policy hidden states to filter candidates, cutting verifier tokens 49-81 percent; the best cost/quality point for our budget.
**88.** **PDR** — *Scaling Test-Time Compute for Agentic Coding*. Joongwon Kim et al. (2026). [arXiv:2604.16529](https://arxiv.org/abs/2604.16529). Why: Summarise rollouts then run recursive tournament selection with no ground truth; comparison cost falls from 32k tokens to about 300.
**89.** **SWE-RM** — *SWE-RM: Execution-free Feedback For Software Engineering Agents*. KaShun Shum et al. (2025). [arXiv:2512.21919](https://arxiv.org/abs/2512.21919). Why: Execution-free reward model worth +7.6 to +10.4 pp through test-time scaling; verifiers must be chosen on calibration, not best-of-N accuracy.
**90.** **Dockerless** — *Dockerless: Environment-Free Program Verifier for Coding Agents*. Wenhao Zeng et al. (2026). [arXiv:2606.28436](https://arxiv.org/abs/2606.28436). Why: +14.3 AUC over the strongest open verifier, but its inputs appear to include a reference patch, which may make it unusable for lone candidates.
**91.** **Danger of Overthinking** — *The Danger of Overthinking: Examining the Reasoning-Action Dilemma in Agentic Tasks*. Alejandro Cuadron et al. (2025). [arXiv:2502.08235](https://arxiv.org/abs/2502.08235). Why: The overthinking score is a free selector worth +30 percent performance at -43 percent cost.
**92.** **LLM-as-a-Judge** — *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. Lianmin Zheng et al. (2023). [arXiv:2306.05685](https://arxiv.org/abs/2306.05685). Why: Judge agreement, position bias and flip rates; the baseline for any automated scoring we do.
**93.** **CriticEval** — *CriticEval: Evaluating Large Language Model as Critic*. Tian Lan et al. (2024). [arXiv:2402.13764](https://arxiv.org/abs/2402.13764). Why: Comparison judgments (48.37 percent) beat correction (34.83 percent); ask the judge to choose, not to fix.
**94.** **CodeJudge** — *CodeJudge: Evaluating Code Generation with Large Language Models*. Weixi Tong et al. (2024). [arXiv:2410.02184](https://arxiv.org/abs/2410.02184). Why: The correct CodeJudge ID; LLM judging of code without execution.
**95.** **Unit Test Improvement at Meta** — *Automated Unit Test Improvement using Large Language Models at Meta*. Nadia Alshahwan et al. (2024). [arXiv:2402.09171](https://arxiv.org/abs/2402.09171). Why: 75 percent of generated tests build and 57 percent pass reliably; the realistic yield for generated-test oracles.
**96.** **SWT-Bench** — *SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents*. Niels Muendler et al. (2024). [arXiv:2406.12952](https://arxiv.org/abs/2406.12952). Why: The actual SWT-Bench; pre-existing suites contain on average 0.0 fail-to-pass tests, so run-tests-until-green is dead on arrival.
**97.** **Advancing Code Coverage** — *Advancing Code Coverage: Incorporating Program Analysis with Large Language Models*. Chen Yang et al. (2024). [arXiv:2404.04966](https://arxiv.org/abs/2404.04966). Why: The branch-coverage paper often mis-cited as SWT-Bench; establishes the regression-oracle-only baseline.
**98.** **ReProAgent** — *ReProAgent: Tool-Augmented Multi-Stage Agentic Generation of Bug Reproduction Tests from Issue Reports*. Quanjun Zhang et al. (2026). [arXiv:2607.09123](https://arxiv.org/abs/2607.09123). Why: 58.43 and 70.30 percent of issues reproduced at 0.14 USD per instance; the cost side of generated fail-to-pass tests.
**99.** **TestPrune** — *Can Old Tests Do New Tricks for Resolving SWE Issues?*. Yang Chen et al. (2025). [arXiv:2510.18270](https://arxiv.org/abs/2510.18270). Why: Reusing and minimising the existing suite gives +6.2-9.0 percent reproduction and +8.0-12.9 percent resolution relative.
**100.** **Snell test-time scaling** — *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters*. Charlie Snell et al. (2024). [arXiv:2408.03314](https://arxiv.org/abs/2408.03314). Why: Adaptive test-time compute is over 4x more compute-efficient than best-of-N; the principle behind our allocator.
**101.** **Bandit TTS** — *Strategic Scaling of Test-Time Compute: A Bandit Learning Approach*. Bowen Zuo et al. (2025). [arXiv:2506.12721](https://arxiv.org/abs/2506.12721). Why: +11.10 pp on MATH-500 and +7.41 pp on LiveCodeBench over uniform allocation at equal budget.
**102.** **UAB** — *Uncertainty-Aware Budget Allocation for Adaptive Test-Time Reasoning*. Manh Nguyen et al. (2026). [arXiv:2605.26849](https://arxiv.org/abs/2605.26849). Why: +3 pp average from a free logprob-derived signal; the cheapest known allocator.
**103.** **CODA** — *CODA: Difficulty-Aware Compute Allocation for Adaptive Reasoning*. Siye Wu et al. (2026). [arXiv:2603.08659](https://arxiv.org/abs/2603.08659). Why: Over 60 percent token reduction on easy tasks; difficulty-aware allocation without a learned controller.
**104.** **AgentTTS** — *AgentTTS: Large Language Model Agent for Test-time Compute-optimal Scaling Strategy in Complex Tasks*. Fali Wang et al. (2025). [arXiv:2508.00890](https://arxiv.org/abs/2508.00890). Why: Per-subtask model and sample budget selection, including a software-development pipeline; assumes one task, unlike our fixed list.
**105.** **Optimizable TTS graph** — *Generalizing Test-time Compute-optimal Scaling as an Optimizable Graph*. Fali Wang et al. (2025). [arXiv:2511.00086](https://arxiv.org/abs/2511.00086). Why: TTS strategy selection as an optimizable computation graph; latency as objective, not a hard deadline.
**106.** **On Time, Within Budget** — *On Time, Within Budget: Constraint-Driven Online Resource Allocation for Agentic Workflows*. Xinglin Wang et al. (2026). [arXiv:2605.06110](https://arxiv.org/abs/2605.06110). Why: The closest prior art to our deadline problem, but for subtasks inside one workflow rather than a sequential task list.
**107.** **TRIAGE** — *TRIAGE: Evaluating Prospective Metacognitive Control in LLMs under Resource Constraints*. Zabir Al Nazi et al. (2026). [arXiv:2605.13414](https://arxiv.org/abs/2605.13414). Why: Documents substantial gaps in prospective metacognitive control; hard-code the allocator.
**108.** **Thinking Hard Not Smart** — *Thinking Hard, Not Smart: Reasoning Models Fail to Ration Test-Time Compute Across Questions*. Chenrui Fan et al. (2026). [arXiv:2608.07968](https://arxiv.org/abs/2608.07968). Why: Models adjust effort reactively and neglect later items; never let Gemma-4 choose its own budget.
**109.** **Doomed from the Start** — *Doomed from the Start: Early Abort of LLM Agent Episodes via a Recall-Controlled Probe Cascade*. Kai Ruan et al. (2026). [arXiv:2607.06503](https://arxiv.org/abs/2607.06503). Why: Anytime early abort saves 37.2-47.1 percent compute at 90 percent recall, but only on TextCraft; no SWE number exists.
**110.** **Memex(RL)** — *Memex(RL): Scaling Long-Horizon LLM Agents via Indexed Experience Memory*. Zhenting Wang et al. (2026). [arXiv:2603.04257](https://arxiv.org/abs/2603.04257). Why: Indexed external memory keeps experience out of context; the unbounded-horizon alternative to compaction.
**111.** **Beyond Compaction** — *Beyond Compaction: Structured Context Eviction for Long-Horizon Agents*. Andrew Semenov et al. (2026). [arXiv:2606.11213](https://arxiv.org/abs/2606.11213). Why: Structured eviction rather than summarisation; a cheaper compaction policy for a 32K window.
**112.** **Context as a Tool** — *Context as a Tool: Context Management for Long-Horizon SWE-Agents*. Shukai Liu et al. (2025). [arXiv:2512.22087](https://arxiv.org/abs/2512.22087). Why: Makes compaction a callable tool the agent controls; relevant to our fixed window and budget.
**113.** **Complexity Trap** — *The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management*. Tobias Lindenbauer et al. (2025). [arXiv:2508.21433](https://arxiv.org/abs/2508.21433). Why: Observation masking matches or beats summarisation at half cost; mask, do not summarise, and keep patch and test state outside the compactable region.
**114.** **AutoCompact** — *AutoCompact: Learning When to Compact Context in Long-Horizon Coding Agents*. Xuan Zhang et al. (2026). [arXiv:2610.02163](https://arxiv.org/abs/2610.02163). Why: Learned compaction adds 9.2 absolute Verified while holding a 16K window that never overflows.
**115.** **LOHA and ACD** — *Compress What You See, Not What You Say: Anchored Context Distillation for Latent-Observation Software Engineering Agents*. Zhensheng Zou et al. (2026). [arXiv:2609.31430](https://arxiv.org/abs/2609.31430). Why: 21.1 percent versus 11.1 percent for full-text prompting at 1.9x throughput; anchored context distillation for latent-observation agents.
**116.** **Long-context limits** — *The Limits of Long-Context Reasoning in Automated Bug Fixing*. Ravi Raju et al. (2026). [arXiv:2602.16069](https://arxiv.org/abs/2602.16069). Why: Successful trajectories are almost always under 20-30k tokens, and perfect retrieval at 64k still only reaches 7 percent for a 30B coder.
**117.** **Smaller Models Smarter Rewards** — *Smaller Models, Smarter Rewards: A Two-Sided Approach to Process and Outcome Rewards*. Jan Niklas Groeneveld et al. (2025). [arXiv:2510.23083](https://arxiv.org/abs/2510.23083). Why: A 3.8B/14B value head yields over 20 percent best-of-N gain; the cheap PRM option.
**118.** **Let's Verify Step by Step** — *Let's Verify Step by Step*. Hunter Lightman et al. (2023). [arXiv:2305.20050](https://arxiv.org/abs/2305.20050). Why: Process supervision substantially beats outcome supervision, but the domain is single-turn maths so transfer to SWE is not automatic.
**119.** **Asking Earns Nothing** — *Asking Earns Nothing: Scoring the Decision to Act in BFCL Multi-Turn*. Yangze Liu et al. (2026). [arXiv:2610.04429](https://arxiv.org/abs/2610.04429). Why: Scores the decision to act rather than only the action; supports tool-call discipline and the pre-dispatch validator.

### 5. Post-training: SFT, RL, distillation & fine-tuning

**120.** **SWE-RL** — *SWE-RL: Advancing LLM Reasoning via Reinforcement Learning on Open Software Evolution*. Yuxiang Wei et al. (2025). [arXiv:2502.18449](https://arxiv.org/abs/2502.18449). Why: Rule-based patch-similarity reward with GRPO; 41.0 percent Verified under an Agentless-Mini scaffold without any execution environment.
**121.** **SWE-Gym** — *Training Software Engineering Agents and Verifiers with SWE-Gym*. Jiayi Pan et al. (2024). [arXiv:2412.21139](https://arxiv.org/abs/2412.21139). Why: The first executable SWE training environment plus a separate verifier; up to +19 pp absolute from training.
**122.** **SWE-smith** — *SWE-smith: Scaling Data for Software Engineering Agents*. John Yang et al. (2025). [arXiv:2504.21798](https://arxiv.org/abs/2504.21798). Why: Synthetic bug injection into any Python repo at 2.32 cents per instance; the recipe for our 1,000-task synthetic dev set.
**123.** **Skywork-SWE** — *Skywork-SWE: Unveiling Data Scaling Laws for Software Engineering in LLMs*. Liang Zeng et al. (2025). [arXiv:2506.19290](https://arxiv.org/abs/2506.19290). Why: Data scaling laws for SWE agents; quantifies how much of the gap is data rather than scale.
**124.** **Kimi-Dev** — *Kimi-Dev: Agentless Training as Skill Prior for SWE-Agents*. Zonghan Yang et al. (2025). [arXiv:2509.23045](https://arxiv.org/abs/2509.23045). Why: 72B full fine-tune reaching 60.4 percent Verified; the ceiling that 30-32B SFT now matches.
**125.** **Nebius RL** — *Training Long-Context, Multi-Turn Software Engineering Agents with Reinforcement Learning*. Alexander Golubev et al. (2025). [arXiv:2508.03501](https://arxiv.org/abs/2508.03501). Why: RFT baseline 20 percent to 39 percent Verified with DAPO at 65k context on Qwen2.5-72B.
**126.** **SWE-Dev** — *SWE-Dev: Building Software Engineering Agents with Training and Inference Scaling*. Haoran Wang et al. (2025). [arXiv:2506.07636](https://arxiv.org/abs/2506.07636). Why: The correct SWE-Dev ID; 23.4 percent at 7B and 36.6 percent at 32B from synthesised tests plus trajectory scaling.
**127.** **SWE-Exp** — *SWE-Exp: Experience-Driven Software Issue Resolution*. Silin Chen et al. (2025). [arXiv:2507.23361](https://arxiv.org/abs/2507.23361). Why: The paper priorart mis-labelled SWE-Dev; experience-driven issue resolution.
**128.** **Satori-SWE** — *Satori-SWE: Evolutionary Test-Time Scaling for Sample-Efficient Software Engineering*. Guangtao Zeng et al. (2025). [arXiv:2505.23604](https://arxiv.org/abs/2505.23604). Why: Evolutionary test-time scaling for sample efficiency; an alternative to independent sampling.
**129.** **SWE-HERO** — *From SWE-ZERO to SWE-HERO: Execution-free to Execution-based Fine-tuning for Software Engineering Agents*. Nikolai Ludwig et al. (2026). [arXiv:2604.01496](https://arxiv.org/abs/2604.01496). Why: 62.2 percent Verified from SFT alone with 300k execution-free plus 13.2k execution-based teacher trajectories; proves the SFT ceiling is far above 47 percent.
**130.** **SERA** — *SERA: Soft-Verified Efficient Repository Agents*. Ethan Shen et al. (2026). [arXiv:2601.20789](https://arxiv.org/abs/2601.20789). Why: 49.5 percent SFT-only at 32K context, 3 epochs and about 40 GPU-days; the closest published analogue to our compute regime.
**131.** **Orchard** — *Orchard: An Open-Source Agentic Modeling Framework*. Baolin Peng et al. (2026). [arXiv:2605.15040](https://arxiv.org/abs/2605.15040). Why: Rubric process-reward RL reaching 69.7 percent, and 73.0 percent with value-model reranking.
**132.** **SWE-World** — *SWE-World: Building Software Engineering Agents in Docker-Free Environments*. Shuang Sun et al. (2026). [arXiv:2602.03419](https://arxiv.org/abs/2602.03419). Why: Docker-free environments taking a base model 6.2 to 52.0 SFT, 55.0 RL and 68.2 with test-time scaling; relevant to our offline sandbox.
**133.** **SWE-Play** — *Training Versatile Coding Agents in Synthetic Environments*. Yiqi Zhu et al. (2025). [arXiv:2512.12216](https://arxiv.org/abs/2512.12216). Why: Generates whole projects, hides the unit tests and forces self-verification; 704 trajectories beat R2E-Gym 3.3k and SWE-smith 5.0k, our best data-efficiency lever.
**134.** **SRFT** — *Step Rejection Fine-Tuning: A Practical Distillation Recipe*. Igor Slinko et al. (2026). [arXiv:2605.10674](https://arxiv.org/abs/2605.10674). Why: Masks loss on erroneous steps while keeping them in context; +3.7 percent over +2.4 percent for plain RFT.
**135.** **PAFT** — *PAFT: Preservation Aware Fine-Tuning for Minimal-Edit Program Repair*. Boyang Yang et al. (2026). [arXiv:2604.03113](https://arxiv.org/abs/2604.03113). Why: A token-level preservation signal yields smaller, more targeted diffs, exactly what protecting PASS_TO_PASS wants.
**136.** **ActObs** — *Do Not Mask the Environment: Observation Supervision Changes How Agents Explore Under RL*. Juzheng Zhang et al. (2026). [arXiv:2609.20715](https://arxiv.org/abs/2609.20715). Why: Supervising observation tokens only pays off after GRPO; changes exploration, so treat as a post-RL lever.
**137.** **EntroPO** — *Building Coding Agents via Entropy-Enhanced Multi-Turn Preference Optimization*. Jiahao Yu et al. (2025). [arXiv:2509.12434](https://arxiv.org/abs/2509.12434). Why: Standard DPO/KTO reduce diversity and break test-time scaling; entropy-preserving preference optimisation ranks first on SWE-bench Lite among open-weight models.
**138.** **GSPO plus LoRA** — *Cross-Benchmark Transfer from RL on Agentic Coding Tasks*. Sushant Mehta et al. (2026). [arXiv:2610.00890](https://arxiv.org/abs/2610.00890). Why: RL-only, one epoch of GSPO, rank-32 LoRA on a 32B-active model over 1,700 expert tasks: +4.7 to +20.0 pp on six benchmarks, with a hard zero if any PASS_TO_PASS fails.
**139.** **Verification Horizon** — *The Verification Horizon: No Silver Bullet for Coding Agent Rewards*. Binghai Wang et al. (2026). [arXiv:2606.26300](https://arxiv.org/abs/2606.26300). Why: Pure test reward reaches a 28.57 percent hacked resolved rate, cut to 0.56 percent with a quality judge and behaviour monitor while clean resolve rises to 60.53 percent.
**140.** **Open-SWE-Traces** — *Open-SWE-Traces: Advancing Dual-Mode Multilingual Distillation for Software Engineering Agents*. Wasi Uddin Ahmad et al. (2026). [arXiv:2606.16038](https://arxiv.org/abs/2606.16038). Why: 30B-scale SFT-only distillation reaching 61.7 percent Verified; also mis-cited in Related-Work section 6.5 as a git-hacking audit.
**141.** **GLM-4.5** — *GLM-4.5: Agentic, Reasoning, and Coding (ARC) Foundation Models*. GLM-4.5 Team (2025). [arXiv:2508.06471](https://arxiv.org/abs/2508.06471). Why: Teacher-scale reference (355B, 23T tokens) used to bound how little a bigger teacher buys; not reproducible here.
**142.** **DAPO** — *DAPO: An Open-Source LLM Reinforcement Learning System at Scale*. Qiying Yu et al. (2025). [arXiv:2503.14476](https://arxiv.org/abs/2503.14476). Why: Clip-higher, dynamic sampling, token-level policy loss and overlong reward shaping; the recipe Nebius used for SWE.
**143.** **GSPO** — *Group Sequence Policy Optimization*. Chujie Zheng et al. (2025). [arXiv:2507.18071](https://arxiv.org/abs/2507.18071). Why: Sequence-level importance ratio and clipping; stabilises MoE RL and underlies the strongest LoRA RL result.
**144.** **QLoRA** — *QLoRA: Efficient Finetuning of Quantized LLMs*. Tim Dettmers et al. (2023). [arXiv:2305.14314](https://arxiv.org/abs/2305.14314). Why: 4-bit base plus LoRA: the only viable training container on 4xL4, and shows activation memory, not adapter memory, dominates.
**145.** **LoRA Learns Less and Forgets Less** — *LoRA Learns Less and Forgets Less*. Dan Biderman et al. (2024). [arXiv:2405.09673](https://arxiv.org/abs/2405.09673). Why: On code and maths LoRA underperforms full fine-tuning, forgets less, and target modules matter more than rank; LoRA is highly learning-rate sensitive.
**146.** **LoRA vs Full Fine-tuning** — *LoRA vs Full Fine-tuning: An Illusion of Equivalence*. Reece Shuttleworth et al. (2024). [arXiv:2410.21228](https://arxiv.org/abs/2410.21228). Why: Intruder dimensions explain why LoRA diverges behaviourally from full fine-tuning even at equal loss.
**147.** **Token-Efficient RL** — *Token-Efficient RL for LLM Reasoning*. Alan Lee et al. (2025). [arXiv:2504.20834](https://arxiv.org/abs/2504.20834). Why: Naive full-token GRPO under LoRA improved nothing at all; budget a reward-variance pilot before any LoRA-RL commitment.
**148.** **Tina** — *Tina: Tiny Reasoning Models via LoRA*. Shangshang Wang et al. (2025). [arXiv:2504.15777](https://arxiv.org/abs/2504.15777). Why: Cheap LoRA plus GRPO recipe that shows LoRA-RL is practical at small scale.
**149.** **SFT or RL for Tool-Calling** — *SFT or RL for Tool-Calling Agents? A Controlled Study Across Data, Method, and Scale*. Md Tahmid Rahman Laskar et al. (2026). [arXiv:2609.17848](https://arxiv.org/abs/2609.17848). Why: SFT plus LoRA is strongest in-distribution in 15 of 18 settings and better preserves agentic behaviour, for tool calling specifically.
**150.** **Procedural Knowledge Is Not Low-Rank** — *Procedural Knowledge Is Not Low-Rank: Why LoRA Fails to Internalize Multi-Step Procedures*. Simon Dennis et al. (2026). [arXiv:2607.21612](https://arxiv.org/abs/2607.21612). Why: LoRA fails uniformly on multi-step procedures (r=16-128, worse at higher rank; full-FT effective rank 761-1026), so the adapter is a format conditioner, not a knowledge injector.
**151.** **DCAS** — *DCAS: Decoupling CLI Agent Scaffolding to Internalize Planning across Scaffolds*. Kishanthan Thangarajah et al. (2026). [arXiv:2608.06113](https://arxiv.org/abs/2608.06113). Why: Adapters trained on OpenHands trajectories degrade under other scaffolds; collect RFT trajectories through our own harness.
**152.** **Terminal-agent trajectories** — *What Makes Interaction Trajectories Effective for Training Terminal Agents?*. Sidi Yang et al. (2026). [arXiv:2606.03461](https://arxiv.org/abs/2606.03461). Why: The pedagogical paradox: a stronger standalone model is not the better teacher; teacher quality beats teacher size.
**153.** **SWE-Protege** — *SWE-Protege: Learning to Selectively Collaborate With an Expert Unlocks Small Language Models as Software Engineering Agents*. Patrick Tser Jern Kon et al. (2026). [arXiv:2602.22124](https://arxiv.org/abs/2602.22124). Why: A 7B taught to selectively call an expert reaches 42.4 percent Pass@1 using four calls and 11 percent of tokens.
**154.** **Practitioner's Guide to Agentic RL** — *A Practitioner's Guide to Multi-turn Agentic Reinforcement Learning*. Ruiyi Wang et al. (2025). [arXiv:2510.01132](https://arxiv.org/abs/2510.01132). Why: Dense turn-level rewards accelerate training but stability depends on the algorithm; there is an optimal SFT-to-RL ratio.
**155.** **CRR** — *Counterfactual Rollout Replay: Forkable Environments as Free Process Rewards for Software Engineering Agents*. Yuanhao Li et al. (2026). [arXiv:2609.33875](https://arxiv.org/abs/2609.33875). Why: Counterfactual process advantages give +5.0 pp over outcome-only GRPO at equal wall clock with no learned PRM, at 321 H100-hours per run.
**156.** **CodeMidas** — *CodeMidas: Scaling Agentic Coding RL Environments from Code Itself*. Bowen Ye et al. (2026). [arXiv:2609.22068](https://arxiv.org/abs/2609.22068). Why: Environment synthesis at 5,545 tasks across 23 languages; environment construction is the expensive, agentic-compute-bound part.
**157.** **Rubric-Based GRM** — *Beyond Verifiable Rewards: Rubric-Based GRM for Reinforced Fine-Tuning SWE Agents*. Jiawei Huang et al. (2026). [arXiv:2604.16335](https://arxiv.org/abs/2604.16335). Why: A rubric reward for RFT filtration beats terminal-score rejection sampling at a 500-trajectory budget.
**158.** **DAgger for LLM agents** — *Revisiting DAgger in the Era of LLM-Agents*. Changhao Li et al. (2026). [arXiv:2605.12913](https://arxiv.org/abs/2605.12913). Why: DAgger-style intervention at 4B reaches 27.3 percent Verified; on-policy correction beats pure imitation.
**159.** **Decoupling KL and Trajectories** — *Decoupling KL and Trajectories: A Unified Perspective for SFT, DAgger, Offline RL, and OPD in LLM Distillation*. Anhao Zhao et al. (2026). [arXiv:2605.16826](https://arxiv.org/abs/2605.16826). Why: Prefix source and KL direction are implicitly coupled; four valid objectives follow, which matters when choosing a distillation recipe.
**160.** **SOPD** — *Step-Level On-Policy Distillation: Interpolating Between On-Policy Distillation and Supervised Fine-Tuning*. Changhui Sun et al. (2026). [arXiv:2608.16333](https://arxiv.org/abs/2608.16333). Why: The teacher responds conditioned on the student trajectory over a whole step rather than a token.
**161.** **RL Starts before RL** — *RL Starts before RL: On Policy Distillation for Better Reinforcement Learning*. Shuai Dong et al. (2026). [arXiv:2609.28145](https://arxiv.org/abs/2609.28145). Why: Students initialised with on-policy distillation beat direct-RL and SFT-then-RL; reverse-KL OPD is better before RL.
**162.** **LAR** — *Latent Action Reparameterization for Efficient Agent Inference*. Wenhao Huang et al. (2026). [arXiv:2605.18597](https://arxiv.org/abs/2605.18597). Why: Latent actions shorten the decision horizon, cutting action tokens and wall clock at equal or better success.
**163.** **Critical-State RL** — *Critical-State RL: Diagnosing Trainable States for Multi-Turn Tool Use*. Zixiang Chen et al. (2026). [arXiv:2609.24985](https://arxiv.org/abs/2609.24985). Why: Identifies which turn should receive the preference/RL gradient; a targeted alternative to whole-trajectory rewards.
**164.** **FLARE** — *FLARE: A Full-Lifecycle Dense Supervision Paradigm for Long-Horizon Coding Agents via Generative Reward Model*. Jingxuan Xu et al. (2026). [arXiv:2609.23808](https://arxiv.org/abs/2609.23808). Why: A lightweight generative reward model gives step-level risk feedback and can intercept high-risk steps at inference.
**165.** **FC-SWE** — *FC-SWE: Failure-Conditioned RL for Long-Horizon Software Engineering Agents*. Jia Liufu et al. (2026). [arXiv:2610.07898](https://arxiv.org/abs/2610.07898). Why: Failure-conditioned GRPO reaches 41.7 percent Resolved@1 at 4B against 38.9 for plain GRPO.
**166.** **Hindsight relabeling** — *Spinning Straw into Gold: Relabeling LLM Agent Trajectories in Hindsight for Successful Demonstrations*. Zichao Li et al. (2026). [arXiv:2607.04235](https://arxiv.org/abs/2607.04235). Why: Relabels completed trajectories with all goals actually achieved, converting failures into usable demonstrations.
**167.** **EEF** — *Exploring Expert Failures Improves LLM Agent Tuning*. Li-Cheng Lan et al. (2025). [arXiv:2504.13145](https://arxiv.org/abs/2504.13145). Why: Mines beneficial actions from failed expert trajectories and excludes harmful ones; WebShop win rate 62 percent.
**168.** **Learning From Failure (NAT)** — *Learning From Failure: Integrating Negative Examples when Fine-tuning Large Language Models as Agents*. Renxi Wang et al. (2024). [arXiv:2402.11651](https://arxiv.org/abs/2402.11651). Why: Simply marking success versus failure improves agent tuning; a near-free data-labelling trick.
**169.** **DeepSeek-R1** — *DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning*. DeepSeek-AI (2025). [arXiv:2501.12948](https://arxiv.org/abs/2501.12948). Why: The RL-for-reasoning reference; listed here because priorart mis-attributed its ID to Large Language Monkeys.

### 6. Failure taxonomies & trajectory analysis

**170.** **MAST** — *Why Do Multi-Agent LLM Systems Fail?*. Mert Cemri et al. (2025). [arXiv:2503.13657](https://arxiv.org/abs/2503.13657). Why: 14 failure modes with inter-annotator kappa 0.88; the annotation bar any taxonomy we publish must clear.
**171.** **Who and When** — *Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems*. Shaokun Zhang et al. (2025). [arXiv:2505.00212](https://arxiv.org/abs/2505.00212). Why: Best zero-shot step attribution is 14.2 percent and some methods fall below random; do not trust automated attributors.
**172.** **AgenTracer** — *AgenTracer: Who Is Inducing Failure in the LLM Agentic Systems?*. Guibin Zhang et al. (2025). [arXiv:2509.03312](https://arxiv.org/abs/2509.03312). Why: Reasoning LLMs score under 10 percent at failure attribution; corroborates the hand-annotation requirement.
**173.** **TRAIL** — *TRAIL: Trace Reasoning and Agentic Issue Localization*. Darshan Deshpande et al. (2025). [arXiv:2505.08638](https://arxiv.org/abs/2505.08638). Why: Best trace judge reaches 11 percent; trace-level judging is weak, so our taxonomy must be hand-annotated with a reported kappa.
**174.** **Coherence Collapse** — *Coherence Collapse: Diagnosing Why Code Agents Fail After Reaching the Right Code*. Myeongsoo Kim et al. (2026). [arXiv:2603.24631](https://arxiv.org/abs/2603.24631). Why: 60-69 percent of capable-model failures reach and edit the correct functions yet still fail; the residual is edit quality, not retrieval.
**175.** **Beyond Final Code** — *Beyond Final Code: A Process-Oriented Error Analysis of Software Development Agents in Real-World GitHub Scenarios*. Zhi Chen et al. (2025). [arXiv:2503.12374](https://arxiv.org/abs/2503.12374). Why: Process-level log mining over 8 agents and 500 issues; found 3 SWE-bench platform bugs affecting fairness.
**176.** **FAMAS** — *Who is Introducing the Failure? Automatically Attributing Failures of Multi-Agent Systems via Spectrum Analysis*. Yu Ge et al. (2025). [arXiv:2509.13782](https://arxiv.org/abs/2509.13782). Why: First spectrum-based multi-agent failure attributor; estimates per-action fault likelihood from repeated runs.
**177.** **Code Agent Behaviour** — *Understanding Code Agent Behaviour: An Empirical Study of Success and Failure Trajectories*. Oorja Majgaonkar et al. (2025). [arXiv:2511.00197](https://arxiv.org/abs/2511.00197). Why: 72-81 percent of trajectories identify the problematic files even when the run fails; supports localisation-as-gate.

### 7. Competition priors (Kaggle and Gemma lineage)

**178.** **Gemma 4 Developer Agent Competition** — *Google - The Gemma 4 Developer Agent Competition, Kaggle 149921 (overview, timeline, evaluation)*. Google DeepMind and Kaggle (2026). [link](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/timeline). Why: The competition this project enters: fixed harness, 4 public repos, hidden tasks, hard wall-clock budget. Non-arXiv.
**179.** **Konwinski Prize** — *Konwinski Prize, Kaggle 2025 (1M USD, contamination-free SWE-bench, open weights only)*. Kaggle and Andy Konwinski (2025). [link](https://www.kaggle.com/competitions/konwinski-prize). Why: Closest true prior: 616 teams, winning score 7.5 percent, and every top-5 solution generated objective fail-to-pass tests. Non-arXiv.
**180.** **Konwinski 2nd place writeup** — *Konwinski Prize, 2nd place solution writeup*. Kaggle competitor (2025). [link](https://www.kaggle.com/competitions/konwinski-prize/writeups/camaro-public-2nd-place-solution). Why: Field evidence for objective test generation, multi-sample consensus verification and minimal patches. Non-arXiv.
**181.** **AIMO Progress Prize 1** — *Winning solution writeup, AI Mathematical Olympiad Progress Prize 1*. Numina and HuggingFace (2024). [link](https://huggingface.co/blog/winning-aimo-progress-prize). Why: Format analogue: 50 hidden problems, offline, 9-hour budget; a 7B with tools and voting beat bigger models. Non-arXiv.
**182.** **NuminaMath 7B TIR** — *NuminaMath 7B TIR (winning model of AIMO Progress Prize 1)*. Jia Li et al. (2024). [link](https://huggingface.co/AI-MO/NuminaMath-7B-TIR). Why: Solved 29 of 50 private problems with self-consistency plus tool-integrated reasoning. Non-arXiv.
**183.** **AIMO 3 writeup** — *AIMO Progress Prize 3, 3rd place solution*. Kaggle competitor (2025). [link](https://www.kaggle.com/competitions/ai-mathematical-olympiad-progress-prize-3/writeups/3rd-place-solution-for-the-aimo3-competition). Why: Public write-up of the same offline hidden-set format at larger scale. Non-arXiv.
**184.** **aimo2** — *aimo2 (public solution repository)*. Imagination Research (2025). [link](https://github.com/imagination-research/aimo2). Why: Released code for the AIMO lineage; a template for reproducible competition code. Non-arXiv.
**185.** **Build with Gemma: JustBuild** — *Build with Gemma: JustBuild (Kaggle hackathon)*. Google and Kaggle (2024). [link](https://www.kaggle.com/competitions/build-with-gemma-justbuild/overview). Why: The judged Gemma hackathon culture the 35k paper lane descends from; one-day builds, not scientific tracks. Non-arXiv.
**186.** **Build With Gemma: Triage In Light Speed** — *Build With Gemma: Triage In Light Speed (Kaggle hackathon)*. Google and Kaggle (2024). [link](https://www.kaggle.com/competitions/build-with-gemma-triage-in-light-speed/overview/evaluation). Why: Second Gemma prior showing the judged rubric style; reproducible, offline, ablation-driven. Non-arXiv.
**187.** **Build with Gemma Bengaluru** — *Build with Gemma Bengaluru AI Sprint, Gemma SME growth and advisory agent*. Kaggle competitor (2024). [link](https://www.kaggle.com/competitions/build-with-gemma-bengaluru-ai-sprint/writeups/gemma-sme-growth-and-advisory-agent). Why: One of many regional Gemma editions; evidence that no Gemma 3 Developer Agent competition exists. Non-arXiv.
**188.** **Google Tunix Hack** — *Google Tunix Hack - Train a model to show its work (competition summary)*. Google and Kaggle (2025). [link](https://competehub.dev/en/competitions/kagglegoogle-tunix-hackathon). Why: The other Gemma-family judged competition in the lineage, with a roughly 100k prize pool. Non-arXiv.
**189.** **Gemma 4 TFD trajectories** — *Gemma 4 TFD Agentic Trajectories and Benchmark (community dataset)*. Kaggle community (2026). [link](https://www.kaggle.com/datasets/rajrajak99/gemma-4-tfd-agentic-trajectories). Why: Possible external supervision for this exact competition; provenance unverified. Non-arXiv.
**190.** **Competition wheelhouse** — *Gemma 4 Developer Agent wheelhouse (competition dataset)*. Kaggle metric datasets (2026). [link](https://www.kaggle.com/datasets/metric/gemma-4-developer-agent-wheelhouse/data). Why: Offline dependency wheelhouse for the sandbox; relevant to install-free task setup. Non-arXiv.
**191.** **Third-party walkthrough** — *Gemma 4 Developer Agent: Learning to Fix a Codebase, One Verified Patch at a Time*. Pilkwang Kim et al. (2026). [link](https://pilkwangkim.github.io/posts/Gemma-4-Developer-Agent-From-Issue-to-Verified-Patch/). Why: Independent walkthrough of this exact competition; third-party, unverified. Non-arXiv.
**192.** **Nebius trajectories blog** — *Nebius OpenHands trajectories with Qwen3-Coder-480B (67k trajectories)*. Nebius (2025). [link](https://nebius.com/blog/posts/openhands-trajectories-with-qwen3-coder-480b). Why: Large public trajectory corpus; scaffold-transfer risk applies if used for our adapter. Non-arXiv.
**193.** **Nebius SWE-rebench blog** — *Introducing SWE-rebench (Nebius release note)*. Nebius (2025). [link](https://nebius.com/blog/posts/introducing-swe-rebench). Why: Release context for the SWE-rebench data supply we would emulate offline. Non-arXiv.

### 8. Tooling, model checkpoints & quantisation

**194.** **Gemma 4 Technical Report** — *Gemma 4 Technical Report*. Gemma Team (2026). [arXiv:2607.02770](https://arxiv.org/abs/2607.02770). Why: The base model family for this competition; source of architecture and post-training facts. Non-arXiv preprint.
**195.** **Gemma 3 Technical Report** — *Gemma 3 Technical Report*. Gemma Team (2025). [arXiv:2503.19786](https://arxiv.org/abs/2503.19786). Why: Predecessor model and its distillation-based post-training; baseline for what changed in Gemma 4.
**196.** **Gemma 2** — *Gemma 2: Improving Open Language Models at a Practical Size*. Gemma Team (2024). [arXiv:2408.00118](https://arxiv.org/abs/2408.00118). Why: Documents knowledge distillation for the 2B/9B sizes; context for the Gemma post-training recipe.
**197.** **Flat Score, Amplified Failures** — *Flat Score, Amplified Failures: How the Error Budget Masks Damage in Quantized LLM Agents*. Jiwon Jang et al. (2026). [arXiv:2607.27275](https://arxiv.org/abs/2607.27275). Why: Evaluates Gemma-4-31B at BF16/INT8/AWQ-INT4 g=32 on tau2-bench: aggregate score looks lossless while tool-name hallucination amplifies up to 2.5x; the single most decision-relevant paper for our checkpoint.
**198.** **Can Compressed LLMs Truly Act?** — *Can Compressed LLMs Truly Act? An Empirical Evaluation of Agentic Capabilities in LLM Compression*. Peijie Dong et al. (2025). [arXiv:2505.19433](https://arxiv.org/abs/2505.19433). Why: 4-bit compression preserves workflow generation and tool use but degrades reasoning-heavy agentic tasks; scopes the damage.
**199.** **Low-Bit Decision Margin** — *Which Decisions Low-Bit Quantization Breaks, and How to Predict Them*. Zekun Wu et al. (2026). [arXiv:2608.06564](https://arxiv.org/abs/2608.06564). Why: Decision-margin model m-prime = c*m + b over 16 models; predicts which decisions survive quantisation.
**200.** **FunctionGemma** — *Extending FunctionGemma for Practical On-Device Mobile Function Calling*. Ali Rezagholizadeh et al. (2026). [arXiv:2609.25373](https://arxiv.org/abs/2609.25373). Why: A 270M model lifted from 29.3 to 76.5 percent tool calling with about 9.5k schema-validated examples; tool calling is a format problem, not a scale problem.
**201.** **Measuring the Serving Stack** — *Measuring the Serving Stack Instead of the Model: Hidden Confounds in Local Tool-Use Evaluation*. Lijuan Tang et al. (2026). [arXiv:2609.26693](https://arxiv.org/abs/2609.26693). Why: In Ollama the tools request is gated per model by a static template flag, so the serving stack can fabricate 0 percent fidelity.
**202.** **Gemma 4 QAT checkpoint** — *google/gemma-4-31B-it-qat-w4a16-ct (model card)*. Google (2026). [link](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct). Why: The exact int4 W4A16 g32 pack-quantized compressed-tensors checkpoint this project runs. Non-arXiv.
**203.** **Gemma 4 31B README** — *google/gemma-4-31B (model card README)*. Google (2026). [link](https://huggingface.co/google/gemma-4-31B/raw/main/README.md). Why: Pinned architecture and hyperparameter facts for the 31B dense base. Non-arXiv.
**204.** **Unsloth QAT analysis** — *Unsloth Gemma 4 QAT documentation and analysis*. Unsloth (2026). [link](https://unsloth.ai/docs/models/gemma-4/qat). Why: Naive Q4_0 re-containerisation of the QAT lattice loses 8.8 points top-1 on 31B; do not convert the checkpoint. Non-arXiv.
**205.** **Unsloth QAT blog** — *Quantization-aware training (QAT) explained, with Gemma 3/4 recovery numbers*. Unsloth (2026). [link](https://unsloth.ai/docs/blog/quantization-aware-training-qat). Why: QAT recovers up to 70 percent of lost accuracy and adds 1-3 percent on GPQA and MMLU Pro. Non-arXiv.
**206.** **Unsloth packed-INT4 QLoRA PR** — *Unsloth PR 11537: packed-INT4 QLoRA training*. Unsloth (2026). [link](https://github.com/unslothai/unsloth/pull/11537). Why: Trains on the weights that were evaluated and published; Route A for our adapter. Non-arXiv.
**207.** **Unsloth Gemma 4 training traps** — *Unsloth issue 5207: Gemma 4 training notes (head_dim 512, grad-norm spikes)*. Unsloth community (2026). [link](https://github.com/unslothai/unsloth/issues/5207). Why: FlashAttention rejects the global-layer head_dim=512 and 31B grad-norm spikes are documented; avoid a real accuracy cost. Non-arXiv.
**208.** **Unsloth Gemma 4 train docs** — *Unsloth Gemma 4 LoRA and QLoRA training documentation*. Unsloth (2026). [link](https://unsloth.ai/docs/models/gemma-4/train). Why: 31B QLoRA at about 22 GB; the practical VRAM envelope on 4xL4. Non-arXiv.
**209.** **Heretic merged direct** — *wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct (model card)*. wnfldchen (2026). [link](https://huggingface.co/wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct). Why: Route B: train on the unquantized lattice, merge and re-serialise; proves the lattice is preserved end to end. Non-arXiv.
**210.** **QAT comparison** — *lew96123/gemma-4-31b-qat COMPARISON.md (PTQ versus QAT head-to-head)*. lew96123 (2026). [link](https://huggingface.co/lew96123/gemma-4-31b-qat/raw/main/COMPARISON.md). Why: PTQ degrades 3-10 percent with KL 0.05-0.10 versus QAT under 1 percent; community measurement. Non-arXiv.
**211.** **vLLM LoRA limit** — *vLLM issue 50059: rank-32 all-layer LoRA is non-reproducible on int4 compressed-tensors models*. vLLM project (2026). [link](https://github.com/vllm-project/vllm/issues/50059). Why: Rank-8 last-8-layer adapters are deterministic while rank-32 all-layer is not on this exact checkpoint family; constrains what we can ship. Non-arXiv.
**212.** **google/mobile-actions** — *google/mobile-actions (schema-validated function-calling dataset)*. Google (2026). [link](https://huggingface.co/datasets/google/mobile-actions). Why: The data shape behind FunctionGemma: your own schema-validated data plus completion-only loss. Non-arXiv.
**213.** **Gemma cookbook** — *google-gemini/gemma-cookbook (official fine-tuning and tool-use recipes)*. Google (2026). [link](https://github.com/google-gemini/gemma-cookbook). Why: First-party recipes for the intended fine-tuning workflow. Non-arXiv.
**214.** **KerasHub LoRA/QLoRA recipe** — *Parameter-efficient fine-tuning of Gemma with LoRA and QLoRA (Keras example)*. Google Keras team (2024). [link](https://keras.io/examples/keras_recipes/parameter_efficient_finetuning_of_gemma_with_lora_and_qlora/). Why: Google first-party LoRA/QLoRA recipe running on JAX and TF backends. Non-arXiv.
**215.** **MaxText LoRA on TPUs** — *MaxText: LoRA fine-tuning on multi-host TPUs*. Google Cloud (2025). [link](https://maxtext.readthedocs.io/en/maxtext-v0.2.4/tutorials/posttraining/lora_on_multi_host.html). Why: Google TPU post-training harness; the alternative compute path if Kaggle grants TPUs. Non-arXiv.
**216.** **MaxText SFT tutorial** — *MaxText SFT on v6e-8 TPU VM (Google Cloud tutorial)*. Google Cloud (2025). [link](https://docs.cloud.google.com/ai-hypercomputer/docs/tutorials/tpu/run-sft-v6e-8-tpu-vm-maxtext). Why: End-to-end supervised fine-tuning on TPU VMs. Non-arXiv.
**217.** **mlx-lm-lora** — *mlx-lm-lora (LoRA/QLoRA for Apple silicon)*. Apple MLX community (2025). [link](https://pypi.org/project/mlx-lm-lora/). Why: Local adapter experimentation path; no MLX Gemma-4 evidence found in this pass. Non-arXiv.
**218.** **Ulysses context parallel** — *DeepSpeed-Ulysses sequence parallelism (HuggingFace blog)*. HuggingFace (2024). [link](https://huggingface.co/blog/ulysses-sp). Why: Supports 16k-32k sequence training when single-GPU memory is exhausted; relevant to the 32K context requirement. Non-arXiv.
**219.** **vLLM prefix caching** — *vLLM automatic prefix caching (documentation)*. vLLM project (2025). [link](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html). Why: Serving-side cache that matters for sequential agent calls with shared prefixes. Non-arXiv.
**220.** **SGLang server args** — *SGLang server arguments and RadixAttention (documentation)*. SGLang project (2025). [link](https://docs.sglang.io/backend/server_args.html). Why: RadixAttention prefix reuse; the alternative serving stack. Non-arXiv.
**221.** **FunctionGemma model card** — *onnx-community/functiongemma-270m-it-ONNX-GQA (model card)*. Google and ONNX community (2026). [link](https://huggingface.co/onnx-community/functiongemma-270m-it-ONNX-GQA/raw/main/README.md). Why: Deliberately different chat format from the base model; the format-conditioning precedent on Gemma 3 270M. Non-arXiv.

---

## Appendix. BibTeX

One block per numbered entry, in the same order. Keys are first-author surname and year plus a short word; organisational authors use the organisation name. Entries 1-221: 174 arXiv records and 47 non-arXiv sources.

```bibtex

@article{jimenez2024swe,
  title         = {{SWE-bench: Can Language Models Resolve Real-World GitHub Issues?}},
  author        = {Jimenez, Carlos E. and others},
  year          = {2024},
  eprint        = {2310.06770},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2310.06770}
}

@article{recht2019imagenet,
  title         = {{Do ImageNet Classifiers Generalize to ImageNet?}},
  author        = {Recht, Benjamin and others},
  year          = {2019},
  eprint        = {1902.10811},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/1902.10811}
}

@article{dehghani2021benchmark,
  title         = {{The Benchmark Lottery}},
  author        = {Dehghani, Mostafa and others},
  year          = {2021},
  eprint        = {2107.07002},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2107.07002}
}

@article{bouthillier2021accounting,
  title         = {{Accounting for Variance in Machine Learning Benchmarks}},
  author        = {Bouthillier, Xavier and others},
  year          = {2021},
  eprint        = {2103.03098},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2103.03098}
}

@article{card2020with,
  title         = {{With Little Power Comes Great Responsibility}},
  author        = {Card, Dallas and others},
  year          = {2020},
  eprint        = {2010.06595},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2010.06595}
}

@article{miller2024error,
  title         = {{Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations}},
  author        = {Miller, Evan and others},
  year          = {2024},
  eprint        = {2411.00640},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2411.00640}
}

@article{bowyer2025use,
  title         = {{Position: Do Not Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints}},
  author        = {Bowyer, Sam and others},
  year          = {2025},
  eprint        = {2503.01747},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.01747}
}

@article{reuel2024betterbench,
  title         = {{BetterBench: Assessing AI Benchmarks, Uncovering Issues, and Establishing Best Practices}},
  author        = {Reuel, Anka and others},
  year          = {2024},
  eprint        = {2411.12990},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2411.12990}
}

@article{wang2026aba,
  title         = {{Automated Benchmark Auditing for AI Agents and Large Language Models}},
  author        = {Wang, Junlin and others},
  year          = {2026},
  eprint        = {2605.26079},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.26079}
}

@article{caban2026measurement,
  title         = {{Measurement Without Validity: The Compounding Reliability Problem in Agentic AI Evaluation}},
  author        = {Caban, William and others},
  year          = {2026},
  eprint        = {2608.00794},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.00794}
}

@article{kuebler2026degradation,
  title         = {{When LLMs get significantly worse: A statistical approach to detect model degradations}},
  author        = {Kuebler, Jonas and others},
  year          = {2026},
  eprint        = {2602.10144},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2602.10144}
}

@article{masters2026rollout,
  title         = {{Rollout Cards: A Reproducibility Standard for Agent Research}},
  author        = {Masters, Charlie and others},
  year          = {2026},
  eprint        = {2605.12131},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.12131}
}

@article{aleithan2024swe,
  title         = {{SWE-Bench+: Enhanced Coding Benchmark for LLMs}},
  author        = {Aleithan, Reem and others},
  year          = {2024},
  eprint        = {2410.06992},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2410.06992}
}

@article{wang2025solved,
  title         = {{Are Solved Issues in SWE-bench Really Solved Correctly? An Empirical Study}},
  author        = {Wang, You and others},
  year          = {2025},
  eprint        = {2503.15223},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.15223}
}

@article{zhang2025swe,
  title         = {{SWE-bench Goes Live!}},
  author        = {Zhang, Linghao and others},
  year          = {2025},
  eprint        = {2505.23419},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.23419}
}

@article{badertdinov2025swe,
  title         = {{SWE-rebench: An Automated Pipeline for Task Collection and Decontaminated Evaluation of Software Engineering Agents}},
  author        = {Badertdinov, Ibragim and others},
  year          = {2025},
  eprint        = {2505.20411},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.20411}
}

@article{badertdinov2026swe,
  title         = {{SWE-rebench V2: Language-Agnostic SWE Task Collection at Scale}},
  author        = {Badertdinov, Ibragim and others},
  year          = {2026},
  eprint        = {2602.23866},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2602.23866}
}

@article{liang2025swe,
  title         = {{The SWE-Bench Illusion: When State-of-the-Art LLMs Remember Instead of Reason}},
  author        = {Liang, Shanchao and others},
  year          = {2025},
  eprint        = {2506.12286},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.12286}
}

@article{garg2025saving,
  title         = {{Saving SWE-Bench: A Benchmark Mutation Approach for Realistic Agent Evaluation}},
  author        = {Garg, Spandan and others},
  year          = {2025},
  eprint        = {2510.08996},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2510.08996}
}

@article{prathifkumar2025model,
  title         = {{Does SWE-Bench-Verified Test Agent Ability or Model Memory?}},
  author        = {Prathifkumar, Thanosan and others},
  year          = {2025},
  eprint        = {2512.10218},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2512.10218}
}

@article{song2026cross,
  title         = {{Cross-Context Verification: Hierarchical Detection of Benchmark Contamination through Session-Isolated Analysis}},
  author        = {Song, Tae-Eun and others},
  year          = {2026},
  eprint        = {2603.21454},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.21454}
}

@article{deng2025swe,
  title         = {{SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?}},
  author        = {Deng, Xiang and others},
  year          = {2025},
  eprint        = {2509.16941},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2509.16941}
}

@article{miserendino2025swe,
  title         = {{SWE-Lancer: Can Frontier LLMs Earn 1 Million Dollars from Real-World Freelance Software Engineering?}},
  author        = {Miserendino, Samuel and others},
  year          = {2025},
  eprint        = {2502.12115},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2502.12115}
}

@article{yao2024tau,
  title         = {{tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains}},
  author        = {Yao, Shunyu and others},
  year          = {2024},
  eprint        = {2406.12045},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.12045}
}

@article{ahmed2024tdd,
  title         = {{TDD-Bench Verified: Can LLMs Generate Tests for Issues Before They Get Resolved?}},
  author        = {Ahmed, Toufique and others},
  year          = {2024},
  eprint        = {2412.02883},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2412.02883}
}

@article{gorinova2026coding,
  title         = {{Position: Coding Benchmarks Are Misaligned with Agentic Software Engineering}},
  author        = {Gorinova, Maria I. and others},
  year          = {2026},
  eprint        = {2606.17799},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.17799}
}

@article{mcfadyen2026inference,
  title         = {{How Inference Compute Shapes Frontier LLM Evaluation}},
  author        = {McFadyen, Jessica and others},
  year          = {2026},
  eprint        = {2606.17930},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.17930}
}

@article{liu2026coding,
  title         = {{Coding Agents Have Converged: Why the SWE-bench Leaderboard Can No Longer Order Its Top Entries, and What to Measure Instead}},
  author        = {Liu, Fengshuo and others},
  year          = {2026},
  eprint        = {2609.17394},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.17394}
}

@article{zhu2026bad,
  title         = {{Bad Genius: Counterfactual-Guided Harness Evolution Beyond Task-Specific Shortcuts}},
  author        = {Zhu, Guojun and others},
  year          = {2026},
  eprint        = {2609.18366},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.18366}
}

@article{coste2026spectral,
  title         = {{The spectral edge of sparse directed Erdoes-Renyi graphs}},
  author        = {Coste, Simon and others},
  year          = {2026},
  eprint        = {2609.18369},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.18369}
}

@article{martinez2025leaderboard,
  title         = {{Dissecting the SWE-Bench Leaderboards: Profiling Submitters and Architectures of LLM- and Agent-Based Repair Systems}},
  author        = {Martinez, Matias and others},
  year          = {2025},
  eprint        = {2506.17208},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.17208}
}

@article{tian2024codehalu,
  title         = {{CodeHalu: Investigating Code Hallucinations in LLMs via Execution-based Verification}},
  author        = {Tian, Yuchen and others},
  year          = {2024},
  eprint        = {2405.00253},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2405.00253}
}

@article{ding2024primevul,
  title         = {{Vulnerability Detection with Code Language Models: How Far Are We?}},
  author        = {Ding, Yangruibo and others},
  year          = {2024},
  eprint        = {2403.18624},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2403.18624}
}

@misc{openai2026retirement,
  title        = {{Why SWE-bench Verified no longer measures frontier coding capabilities}},
  author       = {{OpenAI}},
  year         = {2026},
  howpublished = {\url{https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{openai2024swe,
  title        = {{SWE-bench Verified (official benchmark page)}},
  author       = {{OpenAI}},
  year         = {2024},
  howpublished = {\url{https://www.swebench.com/verified.html}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{arcuri2011briand,
  title        = {{A practical guide for using statistical tests to assess randomized algorithms in software engineering}},
  author       = {Arcuri, Andrea and others},
  year         = {2011},
  howpublished = {\url{https://dl.acm.org/doi/10.1145/1985793.1985795}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{ouyang2024repograph,
  title         = {{RepoGraph: Enhancing AI Software Engineering with Repository-level Code Graph}},
  author        = {Ouyang, Siru and others},
  year          = {2024},
  eprint        = {2410.14684},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2410.14684}
}

@article{chen2025locagent,
  title         = {{LocAgent: Graph-Guided LLM Agents for Code Localization}},
  author        = {Chen, Zhaoling and others},
  year          = {2025},
  eprint        = {2503.09089},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.09089}
}

@article{yang2025kgcompass,
  title         = {{Enhancing repository-level software repair via repository-aware knowledge graphs}},
  author        = {Yang, Boyang and others},
  year          = {2025},
  eprint        = {2503.21710},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.21710}
}

@article{jiang2025cosil,
  title         = {{Issue Localization via LLM-Driven Iterative Code Graph Searching}},
  author        = {Jiang, Zhonghao and others},
  year          = {2025},
  eprint        = {2503.22424},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.22424}
}

@article{zhao2026beyond,
  title         = {{Beyond Localization: Recoverable Headroom and Residual Frontier in Repository-Level RAG-APR}},
  author        = {Zhao, Pengtao and others},
  year          = {2026},
  eprint        = {2603.29067},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.29067}
}

@article{hu2026larger,
  title         = {{LARGER: Lexically Anchored Repository Graph Exploration and Retrieval}},
  author        = {Hu, Yuntong and others},
  year          = {2026},
  eprint        = {2605.16352},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.16352}
}

@article{wei2026semnav,
  title         = {{Semantic Navigation for Issue Localization in Code Repository}},
  author        = {Wei, Yunxiang and others},
  year          = {2026},
  eprint        = {2609.31176},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.31176}
}

@article{bairi2023codeplan,
  title         = {{CodePlan: Repository-level Coding using LLMs and Planning}},
  author        = {Bairi, Ramakrishna and others},
  year          = {2023},
  eprint        = {2309.12499},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2309.12499}
}

@article{liu2024codexgraph,
  title         = {{CodexGraph: Bridging Large Language Models and Code Repositories via Code Graph Databases}},
  author        = {Liu, Xiangyan and others},
  year          = {2024},
  eprint        = {2408.03910},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2408.03910}
}

@article{liu2024graphcoder,
  title         = {{GraphCoder: Enhancing Repository-Level Code Completion via Code Context Graph-based Retrieval and Language Model}},
  author        = {Liu, Wei and others},
  year          = {2024},
  eprint        = {2406.07003},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.07003}
}

@article{bhuiyan2025call,
  title         = {{Call Me Maybe: Enhancing JavaScript Call Graph Construction using Graph Neural Networks}},
  author        = {Bhuiyan, Masudul Hasan Masud and others},
  year          = {2025},
  eprint        = {2506.18191},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.18191}
}

@article{gu2026pyflow,
  title         = {{PyFlow: An Inter-procedural Static Analysis Framework for Python}},
  author        = {Gu, Zinan and others},
  year          = {2026},
  eprint        = {2608.07026},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.07026}
}

@article{chen2026cpygraph,
  title         = {{CPyGraph: A Version-Aware Static Analysis Framework for Native CPython Bytecode}},
  author        = {Chen, Baihong and others},
  year          = {2026},
  eprint        = {2609.25083},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.25083}
}

@article{salis2021pycg,
  title         = {{PyCG: Practical Call Graph Generation in Python}},
  author        = {Salis, Vitalis and others},
  year          = {2021},
  eprint        = {2103.00587},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2103.00587}
}

@article{huang2023jarvis,
  title         = {{Scalable and Precise Application-Centered Call Graph Construction for Python}},
  author        = {Huang, Kaifeng and others},
  year          = {2023},
  eprint        = {2305.05949},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2305.05949}
}

@article{formal2021splade,
  title         = {{SPLADE: Sparse Lexical and Expansion Model for First Stage Ranking}},
  author        = {Formal, Thibault and others},
  year          = {2021},
  eprint        = {2107.05720},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2107.05720}
}

@misc{cormack2009rrf,
  title        = {{Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods}},
  author       = {Cormack, Gordon V. and others},
  year         = {2009},
  howpublished = {\url{https://dl.acm.org/doi/10.1145/1571941.1572114}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{arafat2025citation,
  title         = {{Citation-Grounded Code Comprehension: Preventing LLM Hallucination Through Hybrid Retrieval and Graph-Augmented Context}},
  author        = {Arafat, Jahidul and others},
  year          = {2025},
  eprint        = {2512.12117},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2512.12117}
}

@article{zhang2026core,
  title         = {{CORE-Bench: A Comprehensive Benchmark for Code Retrieval in the Era of Agentic Coding}},
  author        = {Zhang, Fuwei and others},
  year          = {2026},
  eprint        = {2606.11864},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.11864}
}

@article{li2024coir,
  title         = {{CoIR: A Comprehensive Benchmark for Code Information Retrieval Models}},
  author        = {Li, Xiangyang and others},
  year          = {2024},
  eprint        = {2407.02883},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2407.02883}
}

@article{wang2024coderag,
  title         = {{CodeRAG-Bench: Can Retrieval Augment Code Generation?}},
  author        = {Wang, Zora Zhiruo and others},
  year          = {2024},
  eprint        = {2406.14497},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.14497}
}

@article{li2026featlens,
  title         = {{FeatLens: Feature-Guided Dynamic Code Graph Construction and Retrieval for Repository-Level Code Generation}},
  author        = {Li, Xutian and others},
  year          = {2026},
  eprint        = {2609.26480},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.26480}
}

@article{ma2024lingmaagent,
  title         = {{Alibaba LingmaAgent: Improving Automated Issue Resolution via Comprehensive Repository Exploration}},
  author        = {Ma, Yingwei and others},
  year          = {2024},
  eprint        = {2406.01422},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.01422}
}

@article{yu2025orcaloca,
  title         = {{OrcaLoca: An LLM Agent Framework for Software Issue Localization}},
  author        = {Yu, Zhongming and others},
  year          = {2025},
  eprint        = {2502.00350},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2502.00350}
}

@article{xie2025swe,
  title         = {{SWE-Fixer: Training Open-Source LLMs for Effective and Efficient GitHub Issue Resolution}},
  author        = {Xie, Chengxing and others},
  year          = {2025},
  eprint        = {2501.05040},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2501.05040}
}

@article{kim2026a2agent,
  title         = {{A2Agent: Action-Aware Reinforcement Learning for Repository-Level Code Localization Agents}},
  author        = {Kim, Doyeon and others},
  year          = {2026},
  eprint        = {2608.29831},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.29831}
}

@article{wang2025repository,
  title         = {{Improving Code Localization with Repository Memory}},
  author        = {Wang, Boshi and others},
  year          = {2025},
  eprint        = {2510.01003},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2510.01003}
}

@misc{ieee2026historical,
  title        = {{Historical Artifacts Do Not Measurably Improve Knowledge Graph-Augmented Issue Resolution}},
  author       = {{IEEE document 11700062}},
  year         = {2026},
  howpublished = {\url{https://ieeexplore.ieee.org/document/11700062}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{jia2026compressing,
  title         = {{Compressing Code Context for LLM-based Issue Resolution}},
  author        = {Jia, Haoxiang and others},
  year          = {2026},
  eprint        = {2603.28119},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.28119}
}

@article{paul2026octolong,
  title         = {{OctoLong: Mid-Training On Cross-Repository Code Contexts Enhances Long-Context Modeling}},
  author        = {Paul, Indraneil and others},
  year          = {2026},
  eprint        = {2608.05141},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.05141}
}

@misc{melikidis2025feature,
  title        = {{feature-location-benchmark (public benchmark repository)}},
  author       = {Melikidis, Philipp and others},
  year         = {2025},
  howpublished = {\url{https://github.com/philippmelikidis/feature-location-benchmark}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{liu2023lost,
  title         = {{Lost in the Middle: How Language Models Use Long Contexts}},
  author        = {Liu, Nelson F. and others},
  year          = {2023},
  eprint        = {2307.03172},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2307.03172}
}

@article{yang2024swe,
  title         = {{SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering}},
  author        = {Yang, John and others},
  year          = {2024},
  eprint        = {2405.15793},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2405.15793}
}

@article{wang2024openhands,
  title         = {{OpenHands: An Open Platform for AI Software Developers as Generalist Agents}},
  author        = {Wang, Xingyao and others},
  year          = {2024},
  eprint        = {2407.16741},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2407.16741}
}

@article{wang2025openhands,
  title         = {{The OpenHands Software Agent SDK: A Composable and Extensible Foundation for Production Agents}},
  author        = {Wang, Xingyao and others},
  year          = {2025},
  eprint        = {2511.03690},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2511.03690}
}

@article{xia2024agentless,
  title         = {{Agentless: Demystifying LLM-based Software Engineering Agents}},
  author        = {Xia, Chunqiu Steven and others},
  year          = {2024},
  eprint        = {2407.01489},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2407.01489}
}

@article{zhang2024autocoderover,
  title         = {{AutoCodeRover: Autonomous Program Improvement}},
  author        = {Zhang, Yuntong and others},
  year          = {2024},
  eprint        = {2404.05427},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2404.05427}
}

@article{chen2024coder,
  title         = {{CodeR: Issue Resolving with Multi-Agent and Task Graphs}},
  author        = {Chen, Dong and others},
  year          = {2024},
  eprint        = {2406.01304},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.01304}
}

@article{antoniades2024swe,
  title         = {{SWE-Search: Enhancing Software Agents with Monte Carlo Tree Search and Iterative Refinement}},
  author        = {Antoniades, Antonis and others},
  year          = {2024},
  eprint        = {2410.20285},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2410.20285}
}

@article{ehrlich2025codemonkeys,
  title         = {{CodeMonkeys: Scaling Test-Time Compute for Software Engineering}},
  author        = {Ehrlich, Ryan and others},
  year          = {2025},
  eprint        = {2501.14723},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2501.14723}
}

@article{sutawika2026codescout,
  title         = {{CodeScout: An Effective Recipe for Reinforcement Learning of Code Search Agents}},
  author        = {Sutawika, Lintang and others},
  year          = {2026},
  eprint        = {2603.17829},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.17829}
}

@article{mcclendon2026three,
  title         = {{Three Roles, One Model: Role Orchestration at Inference Time to Close the Performance Gap Between Small and Large Agents}},
  author        = {McClendon, S. Aaron and others},
  year          = {2026},
  eprint        = {2604.11465},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2604.11465}
}

@misc{openhands2025lm,
  title        = {{OpenHands LM 32B v0.1 (model card and release blog)}},
  author       = {{OpenHands}},
  year         = {2025},
  howpublished = {\url{https://huggingface.co/OpenHands/openhands-lm-32b-v0.1}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{together2025deepswe,
  title        = {{DeepSWE (Together AI release blog and model card)}},
  author       = {{Together AI}},
  year         = {2025},
  howpublished = {\url{https://www.together.ai/blog/deepswe}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{sweagent2025mini,
  title        = {{mini-swe-agent (minimal agent implementation)}},
  author       = {{SWE-agent project}},
  year         = {2025},
  howpublished = {\url{https://github.com/SWE-agent/mini-swe-agent}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{moatless2024tools,
  title        = {{moatless-tree-search (tree-search agent harness)}},
  author       = {{Moatless Tools}},
  year         = {2024},
  howpublished = {\url{https://pypi.org/project/moatless-tree-search/}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{gauthier2023aider,
  title        = {{Aider repository map documentation and design note}},
  author       = {Gauthier, Paul and others},
  year         = {2023},
  howpublished = {\url{https://aider.chat/docs/repomap.html}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{brown2024large,
  title         = {{Large Language Monkeys: Scaling Inference Compute with Repeated Sampling}},
  author        = {Brown, Bradley and others},
  year          = {2024},
  eprint        = {2407.21787},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2407.21787}
}

@article{jain2025r2e,
  title         = {{R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents}},
  author        = {Jain, Naman and others},
  year          = {2025},
  eprint        = {2504.07164},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2504.07164}
}

@article{ding2026swe,
  title         = {{SWE-Replay: Efficient Test-Time Scaling for Software Engineering Agents}},
  author        = {Ding, Yifeng and others},
  year          = {2026},
  eprint        = {2601.22129},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2601.22129}
}

@article{han2026latentsift,
  title         = {{LatentSift: Policy-State Filtering for Token-Efficient Verification of Software Engineering Agents}},
  author        = {Han, Yuning and others},
  year          = {2026},
  eprint        = {2609.36371},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.36371}
}

@article{kim2026pdr,
  title         = {{Scaling Test-Time Compute for Agentic Coding}},
  author        = {Kim, Joongwon and others},
  year          = {2026},
  eprint        = {2604.16529},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2604.16529}
}

@article{shum2025swe,
  title         = {{SWE-RM: Execution-free Feedback For Software Engineering Agents}},
  author        = {Shum, KaShun and others},
  year          = {2025},
  eprint        = {2512.21919},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2512.21919}
}

@article{zeng2026dockerless,
  title         = {{Dockerless: Environment-Free Program Verifier for Coding Agents}},
  author        = {Zeng, Wenhao and others},
  year          = {2026},
  eprint        = {2606.28436},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.28436}
}

@article{cuadron2025danger,
  title         = {{The Danger of Overthinking: Examining the Reasoning-Action Dilemma in Agentic Tasks}},
  author        = {Cuadron, Alejandro and others},
  year          = {2025},
  eprint        = {2502.08235},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2502.08235}
}

@article{zheng2023llm,
  title         = {{Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena}},
  author        = {Zheng, Lianmin and others},
  year          = {2023},
  eprint        = {2306.05685},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2306.05685}
}

@article{lan2024criticeval,
  title         = {{CriticEval: Evaluating Large Language Model as Critic}},
  author        = {Lan, Tian and others},
  year          = {2024},
  eprint        = {2402.13764},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2402.13764}
}

@article{tong2024codejudge,
  title         = {{CodeJudge: Evaluating Code Generation with Large Language Models}},
  author        = {Tong, Weixi and others},
  year          = {2024},
  eprint        = {2410.02184},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2410.02184}
}

@article{alshahwan2024unit,
  title         = {{Automated Unit Test Improvement using Large Language Models at Meta}},
  author        = {Alshahwan, Nadia and others},
  year          = {2024},
  eprint        = {2402.09171},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2402.09171}
}

@article{muendler2024swt,
  title         = {{SWT-Bench: Testing and Validating Real-World Bug-Fixes with Code Agents}},
  author        = {Muendler, Niels and others},
  year          = {2024},
  eprint        = {2406.12952},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2406.12952}
}

@article{yang2024advancing,
  title         = {{Advancing Code Coverage: Incorporating Program Analysis with Large Language Models}},
  author        = {Yang, Chen and others},
  year          = {2024},
  eprint        = {2404.04966},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2404.04966}
}

@article{zhang2026reproagent,
  title         = {{ReProAgent: Tool-Augmented Multi-Stage Agentic Generation of Bug Reproduction Tests from Issue Reports}},
  author        = {Zhang, Quanjun and others},
  year          = {2026},
  eprint        = {2607.09123},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.09123}
}

@article{chen2025testprune,
  title         = {{Can Old Tests Do New Tricks for Resolving SWE Issues?}},
  author        = {Chen, Yang and others},
  year          = {2025},
  eprint        = {2510.18270},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2510.18270}
}

@article{snell2024test,
  title         = {{Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters}},
  author        = {Snell, Charlie and others},
  year          = {2024},
  eprint        = {2408.03314},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2408.03314}
}

@article{zuo2025bandit,
  title         = {{Strategic Scaling of Test-Time Compute: A Bandit Learning Approach}},
  author        = {Zuo, Bowen and others},
  year          = {2025},
  eprint        = {2506.12721},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.12721}
}

@article{nguyen2026uab,
  title         = {{Uncertainty-Aware Budget Allocation for Adaptive Test-Time Reasoning}},
  author        = {Nguyen, Manh and others},
  year          = {2026},
  eprint        = {2605.26849},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.26849}
}

@article{wu2026coda,
  title         = {{CODA: Difficulty-Aware Compute Allocation for Adaptive Reasoning}},
  author        = {Wu, Siye and others},
  year          = {2026},
  eprint        = {2603.08659},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.08659}
}

@article{wang2025agenttts,
  title         = {{AgentTTS: Large Language Model Agent for Test-time Compute-optimal Scaling Strategy in Complex Tasks}},
  author        = {Wang, Fali and others},
  year          = {2025},
  eprint        = {2508.00890},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2508.00890}
}

@article{wang2025optimizable,
  title         = {{Generalizing Test-time Compute-optimal Scaling as an Optimizable Graph}},
  author        = {Wang, Fali and others},
  year          = {2025},
  eprint        = {2511.00086},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2511.00086}
}

@article{wang2026time,
  title         = {{On Time, Within Budget: Constraint-Driven Online Resource Allocation for Agentic Workflows}},
  author        = {Wang, Xinglin and others},
  year          = {2026},
  eprint        = {2605.06110},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.06110}
}

@article{nazi2026triage,
  title         = {{TRIAGE: Evaluating Prospective Metacognitive Control in LLMs under Resource Constraints}},
  author        = {Nazi, Zabir Al and others},
  year          = {2026},
  eprint        = {2605.13414},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.13414}
}

@article{fan2026thinking,
  title         = {{Thinking Hard, Not Smart: Reasoning Models Fail to Ration Test-Time Compute Across Questions}},
  author        = {Fan, Chenrui and others},
  year          = {2026},
  eprint        = {2608.07968},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.07968}
}

@article{ruan2026doomed,
  title         = {{Doomed from the Start: Early Abort of LLM Agent Episodes via a Recall-Controlled Probe Cascade}},
  author        = {Ruan, Kai and others},
  year          = {2026},
  eprint        = {2607.06503},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.06503}
}

@article{wang2026memex,
  title         = {{Memex(RL): Scaling Long-Horizon LLM Agents via Indexed Experience Memory}},
  author        = {Wang, Zhenting and others},
  year          = {2026},
  eprint        = {2603.04257},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.04257}
}

@article{semenov2026beyond,
  title         = {{Beyond Compaction: Structured Context Eviction for Long-Horizon Agents}},
  author        = {Semenov, Andrew and others},
  year          = {2026},
  eprint        = {2606.11213},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.11213}
}

@article{liu2025context,
  title         = {{Context as a Tool: Context Management for Long-Horizon SWE-Agents}},
  author        = {Liu, Shukai and others},
  year          = {2025},
  eprint        = {2512.22087},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2512.22087}
}

@article{lindenbauer2025complexity,
  title         = {{The Complexity Trap: Simple Observation Masking Is as Efficient as LLM Summarization for Agent Context Management}},
  author        = {Lindenbauer, Tobias and others},
  year          = {2025},
  eprint        = {2508.21433},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2508.21433}
}

@article{zhang2026autocompact,
  title         = {{AutoCompact: Learning When to Compact Context in Long-Horizon Coding Agents}},
  author        = {Zhang, Xuan and others},
  year          = {2026},
  eprint        = {2610.02163},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2610.02163}
}

@article{zou2026loha,
  title         = {{Compress What You See, Not What You Say: Anchored Context Distillation for Latent-Observation Software Engineering Agents}},
  author        = {Zou, Zhensheng and others},
  year          = {2026},
  eprint        = {2609.31430},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.31430}
}

@article{raju2026long,
  title         = {{The Limits of Long-Context Reasoning in Automated Bug Fixing}},
  author        = {Raju, Ravi and others},
  year          = {2026},
  eprint        = {2602.16069},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2602.16069}
}

@article{groeneveld2025smaller,
  title         = {{Smaller Models, Smarter Rewards: A Two-Sided Approach to Process and Outcome Rewards}},
  author        = {Groeneveld, Jan Niklas and others},
  year          = {2025},
  eprint        = {2510.23083},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2510.23083}
}

@article{lightman2023let,
  title         = {{Let's Verify Step by Step}},
  author        = {Lightman, Hunter and others},
  year          = {2023},
  eprint        = {2305.20050},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2305.20050}
}

@article{liu2026asking,
  title         = {{Asking Earns Nothing: Scoring the Decision to Act in BFCL Multi-Turn}},
  author        = {Liu, Yangze and others},
  year          = {2026},
  eprint        = {2610.04429},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2610.04429}
}

@article{wei2025swe,
  title         = {{SWE-RL: Advancing LLM Reasoning via Reinforcement Learning on Open Software Evolution}},
  author        = {Wei, Yuxiang and others},
  year          = {2025},
  eprint        = {2502.18449},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2502.18449}
}

@article{pan2024swe,
  title         = {{Training Software Engineering Agents and Verifiers with SWE-Gym}},
  author        = {Pan, Jiayi and others},
  year          = {2024},
  eprint        = {2412.21139},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2412.21139}
}

@article{yang2025swe,
  title         = {{SWE-smith: Scaling Data for Software Engineering Agents}},
  author        = {Yang, John and others},
  year          = {2025},
  eprint        = {2504.21798},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2504.21798}
}

@article{zeng2025skywork,
  title         = {{Skywork-SWE: Unveiling Data Scaling Laws for Software Engineering in LLMs}},
  author        = {Zeng, Liang and others},
  year          = {2025},
  eprint        = {2506.19290},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.19290}
}

@article{yang2025kimi,
  title         = {{Kimi-Dev: Agentless Training as Skill Prior for SWE-Agents}},
  author        = {Yang, Zonghan and others},
  year          = {2025},
  eprint        = {2509.23045},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2509.23045}
}

@article{golubev2025nebius,
  title         = {{Training Long-Context, Multi-Turn Software Engineering Agents with Reinforcement Learning}},
  author        = {Golubev, Alexander and others},
  year          = {2025},
  eprint        = {2508.03501},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2508.03501}
}

@article{wang2025swe,
  title         = {{SWE-Dev: Building Software Engineering Agents with Training and Inference Scaling}},
  author        = {Wang, Haoran and others},
  year          = {2025},
  eprint        = {2506.07636},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2506.07636}
}

@article{chen2025swe,
  title         = {{SWE-Exp: Experience-Driven Software Issue Resolution}},
  author        = {Chen, Silin and others},
  year          = {2025},
  eprint        = {2507.23361},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2507.23361}
}

@article{zeng2025satori,
  title         = {{Satori-SWE: Evolutionary Test-Time Scaling for Sample-Efficient Software Engineering}},
  author        = {Zeng, Guangtao and others},
  year          = {2025},
  eprint        = {2505.23604},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.23604}
}

@article{ludwig2026swe,
  title         = {{From SWE-ZERO to SWE-HERO: Execution-free to Execution-based Fine-tuning for Software Engineering Agents}},
  author        = {Ludwig, Nikolai and others},
  year          = {2026},
  eprint        = {2604.01496},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2604.01496}
}

@article{shen2026sera,
  title         = {{SERA: Soft-Verified Efficient Repository Agents}},
  author        = {Shen, Ethan and others},
  year          = {2026},
  eprint        = {2601.20789},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2601.20789}
}

@article{peng2026orchard,
  title         = {{Orchard: An Open-Source Agentic Modeling Framework}},
  author        = {Peng, Baolin and others},
  year          = {2026},
  eprint        = {2605.15040},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.15040}
}

@article{sun2026swe,
  title         = {{SWE-World: Building Software Engineering Agents in Docker-Free Environments}},
  author        = {Sun, Shuang and others},
  year          = {2026},
  eprint        = {2602.03419},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2602.03419}
}

@article{zhu2025swe,
  title         = {{Training Versatile Coding Agents in Synthetic Environments}},
  author        = {Zhu, Yiqi and others},
  year          = {2025},
  eprint        = {2512.12216},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2512.12216}
}

@article{slinko2026srft,
  title         = {{Step Rejection Fine-Tuning: A Practical Distillation Recipe}},
  author        = {Slinko, Igor and others},
  year          = {2026},
  eprint        = {2605.10674},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.10674}
}

@article{yang2026paft,
  title         = {{PAFT: Preservation Aware Fine-Tuning for Minimal-Edit Program Repair}},
  author        = {Yang, Boyang and others},
  year          = {2026},
  eprint        = {2604.03113},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2604.03113}
}

@article{zhang2026actobs,
  title         = {{Do Not Mask the Environment: Observation Supervision Changes How Agents Explore Under RL}},
  author        = {Zhang, Juzheng and others},
  year          = {2026},
  eprint        = {2609.20715},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.20715}
}

@article{yu2025entropo,
  title         = {{Building Coding Agents via Entropy-Enhanced Multi-Turn Preference Optimization}},
  author        = {Yu, Jiahao and others},
  year          = {2025},
  eprint        = {2509.12434},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2509.12434}
}

@article{mehta2026gspo,
  title         = {{Cross-Benchmark Transfer from RL on Agentic Coding Tasks}},
  author        = {Mehta, Sushant and others},
  year          = {2026},
  eprint        = {2610.00890},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2610.00890}
}

@article{wang2026verification,
  title         = {{The Verification Horizon: No Silver Bullet for Coding Agent Rewards}},
  author        = {Wang, Binghai and others},
  year          = {2026},
  eprint        = {2606.26300},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.26300}
}

@article{ahmad2026open,
  title         = {{Open-SWE-Traces: Advancing Dual-Mode Multilingual Distillation for Software Engineering Agents}},
  author        = {Ahmad, Wasi Uddin and others},
  year          = {2026},
  eprint        = {2606.16038},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.16038}
}

@article{glm452025glm,
  title         = {{GLM-4.5: Agentic, Reasoning, and Coding (ARC) Foundation Models}},
  author        = {{GLM-4.5 Team}},
  year          = {2025},
  eprint        = {2508.06471},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2508.06471}
}

@article{yu2025dapo,
  title         = {{DAPO: An Open-Source LLM Reinforcement Learning System at Scale}},
  author        = {Yu, Qiying and others},
  year          = {2025},
  eprint        = {2503.14476},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.14476}
}

@article{zheng2025gspo,
  title         = {{Group Sequence Policy Optimization}},
  author        = {Zheng, Chujie and others},
  year          = {2025},
  eprint        = {2507.18071},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2507.18071}
}

@article{dettmers2023qlora,
  title         = {{QLoRA: Efficient Finetuning of Quantized LLMs}},
  author        = {Dettmers, Tim and others},
  year          = {2023},
  eprint        = {2305.14314},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2305.14314}
}

@article{biderman2024lora,
  title         = {{LoRA Learns Less and Forgets Less}},
  author        = {Biderman, Dan and others},
  year          = {2024},
  eprint        = {2405.09673},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2405.09673}
}

@article{shuttleworth2024lora,
  title         = {{LoRA vs Full Fine-tuning: An Illusion of Equivalence}},
  author        = {Shuttleworth, Reece and others},
  year          = {2024},
  eprint        = {2410.21228},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2410.21228}
}

@article{lee2025token,
  title         = {{Token-Efficient RL for LLM Reasoning}},
  author        = {Lee, Alan and others},
  year          = {2025},
  eprint        = {2504.20834},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2504.20834}
}

@article{wang2025tina,
  title         = {{Tina: Tiny Reasoning Models via LoRA}},
  author        = {Wang, Shangshang and others},
  year          = {2025},
  eprint        = {2504.15777},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2504.15777}
}

@article{laskar2026sft,
  title         = {{SFT or RL for Tool-Calling Agents? A Controlled Study Across Data, Method, and Scale}},
  author        = {Laskar, Md Tahmid Rahman and others},
  year          = {2026},
  eprint        = {2609.17848},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.17848}
}

@article{dennis2026procedural,
  title         = {{Procedural Knowledge Is Not Low-Rank: Why LoRA Fails to Internalize Multi-Step Procedures}},
  author        = {Dennis, Simon and others},
  year          = {2026},
  eprint        = {2607.21612},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.21612}
}

@article{thangarajah2026dcas,
  title         = {{DCAS: Decoupling CLI Agent Scaffolding to Internalize Planning across Scaffolds}},
  author        = {Thangarajah, Kishanthan and others},
  year          = {2026},
  eprint        = {2608.06113},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.06113}
}

@article{yang2026terminal,
  title         = {{What Makes Interaction Trajectories Effective for Training Terminal Agents?}},
  author        = {Yang, Sidi and others},
  year          = {2026},
  eprint        = {2606.03461},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2606.03461}
}

@article{kon2026swe,
  title         = {{SWE-Protege: Learning to Selectively Collaborate With an Expert Unlocks Small Language Models as Software Engineering Agents}},
  author        = {Kon, Patrick Tser Jern and others},
  year          = {2026},
  eprint        = {2602.22124},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2602.22124}
}

@article{wang2025practitioner,
  title         = {{A Practitioner's Guide to Multi-turn Agentic Reinforcement Learning}},
  author        = {Wang, Ruiyi and others},
  year          = {2025},
  eprint        = {2510.01132},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2510.01132}
}

@article{li2026crr,
  title         = {{Counterfactual Rollout Replay: Forkable Environments as Free Process Rewards for Software Engineering Agents}},
  author        = {Li, Yuanhao and others},
  year          = {2026},
  eprint        = {2609.33875},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.33875}
}

@article{ye2026codemidas,
  title         = {{CodeMidas: Scaling Agentic Coding RL Environments from Code Itself}},
  author        = {Ye, Bowen and others},
  year          = {2026},
  eprint        = {2609.22068},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.22068}
}

@article{huang2026rubric,
  title         = {{Beyond Verifiable Rewards: Rubric-Based GRM for Reinforced Fine-Tuning SWE Agents}},
  author        = {Huang, Jiawei and others},
  year          = {2026},
  eprint        = {2604.16335},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2604.16335}
}

@article{li2026dagger,
  title         = {{Revisiting DAgger in the Era of LLM-Agents}},
  author        = {Li, Changhao and others},
  year          = {2026},
  eprint        = {2605.12913},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.12913}
}

@article{zhao2026decoupling,
  title         = {{Decoupling KL and Trajectories: A Unified Perspective for SFT, DAgger, Offline RL, and OPD in LLM Distillation}},
  author        = {Zhao, Anhao and others},
  year          = {2026},
  eprint        = {2605.16826},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.16826}
}

@article{sun2026sopd,
  title         = {{Step-Level On-Policy Distillation: Interpolating Between On-Policy Distillation and Supervised Fine-Tuning}},
  author        = {Sun, Changhui and others},
  year          = {2026},
  eprint        = {2608.16333},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.16333}
}

@article{dong2026rl,
  title         = {{RL Starts before RL: On Policy Distillation for Better Reinforcement Learning}},
  author        = {Dong, Shuai and others},
  year          = {2026},
  eprint        = {2609.28145},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.28145}
}

@article{huang2026lar,
  title         = {{Latent Action Reparameterization for Efficient Agent Inference}},
  author        = {Huang, Wenhao and others},
  year          = {2026},
  eprint        = {2605.18597},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2605.18597}
}

@article{chen2026critical,
  title         = {{Critical-State RL: Diagnosing Trainable States for Multi-Turn Tool Use}},
  author        = {Chen, Zixiang and others},
  year          = {2026},
  eprint        = {2609.24985},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.24985}
}

@article{xu2026flare,
  title         = {{FLARE: A Full-Lifecycle Dense Supervision Paradigm for Long-Horizon Coding Agents via Generative Reward Model}},
  author        = {Xu, Jingxuan and others},
  year          = {2026},
  eprint        = {2609.23808},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.23808}
}

@article{liufu2026fc,
  title         = {{FC-SWE: Failure-Conditioned RL for Long-Horizon Software Engineering Agents}},
  author        = {Liufu, Jia and others},
  year          = {2026},
  eprint        = {2610.07898},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2610.07898}
}

@article{li2026hindsight,
  title         = {{Spinning Straw into Gold: Relabeling LLM Agent Trajectories in Hindsight for Successful Demonstrations}},
  author        = {Li, Zichao and others},
  year          = {2026},
  eprint        = {2607.04235},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.04235}
}

@article{lan2025eef,
  title         = {{Exploring Expert Failures Improves LLM Agent Tuning}},
  author        = {Lan, Li-Cheng and others},
  year          = {2025},
  eprint        = {2504.13145},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2504.13145}
}

@article{wang2024learning,
  title         = {{Learning From Failure: Integrating Negative Examples when Fine-tuning Large Language Models as Agents}},
  author        = {Wang, Renxi and others},
  year          = {2024},
  eprint        = {2402.11651},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2402.11651}
}

@article{deepseekai2025deepseek,
  title         = {{DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning}},
  author        = {{DeepSeek-AI}},
  year          = {2025},
  eprint        = {2501.12948},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2501.12948}
}

@article{cemri2025mast,
  title         = {{Why Do Multi-Agent LLM Systems Fail?}},
  author        = {Cemri, Mert and others},
  year          = {2025},
  eprint        = {2503.13657},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.13657}
}

@article{zhang2025who,
  title         = {{Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems}},
  author        = {Zhang, Shaokun and others},
  year          = {2025},
  eprint        = {2505.00212},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.00212}
}

@article{zhang2025agentracer,
  title         = {{AgenTracer: Who Is Inducing Failure in the LLM Agentic Systems?}},
  author        = {Zhang, Guibin and others},
  year          = {2025},
  eprint        = {2509.03312},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2509.03312}
}

@article{deshpande2025trail,
  title         = {{TRAIL: Trace Reasoning and Agentic Issue Localization}},
  author        = {Deshpande, Darshan and others},
  year          = {2025},
  eprint        = {2505.08638},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.08638}
}

@article{kim2026coherence,
  title         = {{Coherence Collapse: Diagnosing Why Code Agents Fail After Reaching the Right Code}},
  author        = {Kim, Myeongsoo and others},
  year          = {2026},
  eprint        = {2603.24631},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2603.24631}
}

@article{chen2025beyond,
  title         = {{Beyond Final Code: A Process-Oriented Error Analysis of Software Development Agents in Real-World GitHub Scenarios}},
  author        = {Chen, Zhi and others},
  year          = {2025},
  eprint        = {2503.12374},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.12374}
}

@article{ge2025famas,
  title         = {{Who is Introducing the Failure? Automatically Attributing Failures of Multi-Agent Systems via Spectrum Analysis}},
  author        = {Ge, Yu and others},
  year          = {2025},
  eprint        = {2509.13782},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2509.13782}
}

@article{majgaonkar2025code,
  title         = {{Understanding Code Agent Behaviour: An Empirical Study of Success and Failure Trajectories}},
  author        = {Majgaonkar, Oorja and others},
  year          = {2025},
  eprint        = {2511.00197},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2511.00197}
}

@misc{google2026gemma,
  title        = {{Google - The Gemma 4 Developer Agent Competition, Kaggle 149921 (overview, timeline, evaluation)}},
  author       = {{Google DeepMind and Kaggle}},
  year         = {2026},
  howpublished = {\url{https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/timeline}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2025konwinski,
  title        = {{Konwinski Prize, Kaggle 2025 (1M USD, contamination-free SWE-bench, open weights only)}},
  author       = {{Kaggle and Andy Konwinski}},
  year         = {2025},
  howpublished = {\url{https://www.kaggle.com/competitions/konwinski-prize}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2025konwinskib,
  title        = {{Konwinski Prize, 2nd place solution writeup}},
  author       = {{Kaggle competitor}},
  year         = {2025},
  howpublished = {\url{https://www.kaggle.com/competitions/konwinski-prize/writeups/camaro-public-2nd-place-solution}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{numina2024aimo,
  title        = {{Winning solution writeup, AI Mathematical Olympiad Progress Prize 1}},
  author       = {{Numina and HuggingFace}},
  year         = {2024},
  howpublished = {\url{https://huggingface.co/blog/winning-aimo-progress-prize}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{li2024numinamath,
  title        = {{NuminaMath 7B TIR (winning model of AIMO Progress Prize 1)}},
  author       = {Li, Jia and others},
  year         = {2024},
  howpublished = {\url{https://huggingface.co/AI-MO/NuminaMath-7B-TIR}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2025aimo,
  title        = {{AIMO Progress Prize 3, 3rd place solution}},
  author       = {{Kaggle competitor}},
  year         = {2025},
  howpublished = {\url{https://www.kaggle.com/competitions/ai-mathematical-olympiad-progress-prize-3/writeups/3rd-place-solution-for-the-aimo3-competition}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{imagination2025aimo2,
  title        = {{aimo2 (public solution repository)}},
  author       = {{Imagination Research}},
  year         = {2025},
  howpublished = {\url{https://github.com/imagination-research/aimo2}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2024build,
  title        = {{Build with Gemma: JustBuild (Kaggle hackathon)}},
  author       = {{Google and Kaggle}},
  year         = {2024},
  howpublished = {\url{https://www.kaggle.com/competitions/build-with-gemma-justbuild/overview}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2024buildb,
  title        = {{Build With Gemma: Triage In Light Speed (Kaggle hackathon)}},
  author       = {{Google and Kaggle}},
  year         = {2024},
  howpublished = {\url{https://www.kaggle.com/competitions/build-with-gemma-triage-in-light-speed/overview/evaluation}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2024build,
  title        = {{Build with Gemma Bengaluru AI Sprint, Gemma SME growth and advisory agent}},
  author       = {{Kaggle competitor}},
  year         = {2024},
  howpublished = {\url{https://www.kaggle.com/competitions/build-with-gemma-bengaluru-ai-sprint/writeups/gemma-sme-growth-and-advisory-agent}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2025tunix,
  title        = {{Google Tunix Hack - Train a model to show its work (competition summary)}},
  author       = {{Google and Kaggle}},
  year         = {2025},
  howpublished = {\url{https://competehub.dev/en/competitions/kagglegoogle-tunix-hackathon}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2026gemma,
  title        = {{Gemma 4 TFD Agentic Trajectories and Benchmark (community dataset)}},
  author       = {{Kaggle community}},
  year         = {2026},
  howpublished = {\url{https://www.kaggle.com/datasets/rajrajak99/gemma-4-tfd-agentic-trajectories}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kaggle2026competition,
  title        = {{Gemma 4 Developer Agent wheelhouse (competition dataset)}},
  author       = {{Kaggle metric datasets}},
  year         = {2026},
  howpublished = {\url{https://www.kaggle.com/datasets/metric/gemma-4-developer-agent-wheelhouse/data}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{kim2026third,
  title        = {{Gemma 4 Developer Agent: Learning to Fix a Codebase, One Verified Patch at a Time}},
  author       = {Kim, Pilkwang and others},
  year         = {2026},
  howpublished = {\url{https://pilkwangkim.github.io/posts/Gemma-4-Developer-Agent-From-Issue-to-Verified-Patch/}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{nebius2025trajectories,
  title        = {{Nebius OpenHands trajectories with Qwen3-Coder-480B (67k trajectories)}},
  author       = {{Nebius}},
  year         = {2025},
  howpublished = {\url{https://nebius.com/blog/posts/openhands-trajectories-with-qwen3-coder-480b}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{nebius2025swe,
  title        = {{Introducing SWE-rebench (Nebius release note)}},
  author       = {{Nebius}},
  year         = {2025},
  howpublished = {\url{https://nebius.com/blog/posts/introducing-swe-rebench}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@article{gemma20264,
  title         = {{Gemma 4 Technical Report}},
  author        = {{Gemma Team}},
  year          = {2026},
  eprint        = {2607.02770},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.02770}
}

@article{gemma20253,
  title         = {{Gemma 3 Technical Report}},
  author        = {{Gemma Team}},
  year          = {2025},
  eprint        = {2503.19786},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2503.19786}
}

@article{gemma20242,
  title         = {{Gemma 2: Improving Open Language Models at a Practical Size}},
  author        = {{Gemma Team}},
  year          = {2024},
  eprint        = {2408.00118},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2408.00118}
}

@article{jang2026flat,
  title         = {{Flat Score, Amplified Failures: How the Error Budget Masks Damage in Quantized LLM Agents}},
  author        = {Jang, Jiwon and others},
  year          = {2026},
  eprint        = {2607.27275},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2607.27275}
}

@article{dong2025compressed,
  title         = {{Can Compressed LLMs Truly Act? An Empirical Evaluation of Agentic Capabilities in LLM Compression}},
  author        = {Dong, Peijie and others},
  year          = {2025},
  eprint        = {2505.19433},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2505.19433}
}

@article{wu2026low,
  title         = {{Which Decisions Low-Bit Quantization Breaks, and How to Predict Them}},
  author        = {Wu, Zekun and others},
  year          = {2026},
  eprint        = {2608.06564},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2608.06564}
}

@article{rezagholizadeh2026functiongemma,
  title         = {{Extending FunctionGemma for Practical On-Device Mobile Function Calling}},
  author        = {Rezagholizadeh, Ali and others},
  year          = {2026},
  eprint        = {2609.25373},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.25373}
}

@article{tang2026measuring,
  title         = {{Measuring the Serving Stack Instead of the Model: Hidden Confounds in Local Tool-Use Evaluation}},
  author        = {Tang, Lijuan and others},
  year          = {2026},
  eprint        = {2609.26693},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2609.26693}
}

@misc{google2026gemmab,
  title        = {{google/gemma-4-31B-it-qat-w4a16-ct (model card)}},
  author       = {{Google}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2026gemmac,
  title        = {{google/gemma-4-31B (model card README)}},
  author       = {{Google}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/google/gemma-4-31B/raw/main/README.md}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{unsloth2026qat,
  title        = {{Unsloth Gemma 4 QAT documentation and analysis}},
  author       = {{Unsloth}},
  year         = {2026},
  howpublished = {\url{https://unsloth.ai/docs/models/gemma-4/qat}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{unsloth2026qatb,
  title        = {{Quantization-aware training (QAT) explained, with Gemma 3/4 recovery numbers}},
  author       = {{Unsloth}},
  year         = {2026},
  howpublished = {\url{https://unsloth.ai/docs/blog/quantization-aware-training-qat}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{unsloth2026packed,
  title        = {{Unsloth PR 11537: packed-INT4 QLoRA training}},
  author       = {{Unsloth}},
  year         = {2026},
  howpublished = {\url{https://github.com/unslothai/unsloth/pull/11537}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{unsloth2026gemma,
  title        = {{Unsloth issue 5207: Gemma 4 training notes (head_dim 512, grad-norm spikes)}},
  author       = {{Unsloth community}},
  year         = {2026},
  howpublished = {\url{https://github.com/unslothai/unsloth/issues/5207}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{unsloth2026gemmab,
  title        = {{Unsloth Gemma 4 LoRA and QLoRA training documentation}},
  author       = {{Unsloth}},
  year         = {2026},
  howpublished = {\url{https://unsloth.ai/docs/models/gemma-4/train}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{wnfldchen2026heretic,
  title        = {{wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct (model card)}},
  author       = {{wnfldchen}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{lew961232026qat,
  title        = {{lew96123/gemma-4-31b-qat COMPARISON.md (PTQ versus QAT head-to-head)}},
  author       = {{lew96123}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/lew96123/gemma-4-31b-qat/raw/main/COMPARISON.md}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{vllm2026lora,
  title        = {{vLLM issue 50059: rank-32 all-layer LoRA is non-reproducible on int4 compressed-tensors models}},
  author       = {{vLLM project}},
  year         = {2026},
  howpublished = {\url{https://github.com/vllm-project/vllm/issues/50059}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2026mobile,
  title        = {{google/mobile-actions (schema-validated function-calling dataset)}},
  author       = {{Google}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/datasets/google/mobile-actions}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2026gemmad,
  title        = {{google-gemini/gemma-cookbook (official fine-tuning and tool-use recipes)}},
  author       = {{Google}},
  year         = {2026},
  howpublished = {\url{https://github.com/google-gemini/gemma-cookbook}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2024kerashub,
  title        = {{Parameter-efficient fine-tuning of Gemma with LoRA and QLoRA (Keras example)}},
  author       = {{Google Keras team}},
  year         = {2024},
  howpublished = {\url{https://keras.io/examples/keras_recipes/parameter_efficient_finetuning_of_gemma_with_lora_and_qlora/}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2025maxtext,
  title        = {{MaxText: LoRA fine-tuning on multi-host TPUs}},
  author       = {{Google Cloud}},
  year         = {2025},
  howpublished = {\url{https://maxtext.readthedocs.io/en/maxtext-v0.2.4/tutorials/posttraining/lora_on_multi_host.html}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2025maxtextb,
  title        = {{MaxText SFT on v6e-8 TPU VM (Google Cloud tutorial)}},
  author       = {{Google Cloud}},
  year         = {2025},
  howpublished = {\url{https://docs.cloud.google.com/ai-hypercomputer/docs/tutorials/tpu/run-sft-v6e-8-tpu-vm-maxtext}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{apple2025mlx,
  title        = {{mlx-lm-lora (LoRA/QLoRA for Apple silicon)}},
  author       = {{Apple MLX community}},
  year         = {2025},
  howpublished = {\url{https://pypi.org/project/mlx-lm-lora/}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{huggingface2024ulysses,
  title        = {{DeepSpeed-Ulysses sequence parallelism (HuggingFace blog)}},
  author       = {{HuggingFace}},
  year         = {2024},
  howpublished = {\url{https://huggingface.co/blog/ulysses-sp}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{vllm2025prefix,
  title        = {{vLLM automatic prefix caching (documentation)}},
  author       = {{vLLM project}},
  year         = {2025},
  howpublished = {\url{https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{sglang2025server,
  title        = {{SGLang server arguments and RadixAttention (documentation)}},
  author       = {{SGLang project}},
  year         = {2025},
  howpublished = {\url{https://docs.sglang.io/backend/server_args.html}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

@misc{google2026functiongemma,
  title        = {{onnx-community/functiongemma-270m-it-ONNX-GQA (model card)}},
  author       = {{Google and ONNX community}},
  year         = {2026},
  howpublished = {\url{https://huggingface.co/onnx-community/functiongemma-270m-it-ONNX-GQA/raw/main/README.md}},
  note         = {Non-arXiv source; verified accessible 2026-10-12}
}

```

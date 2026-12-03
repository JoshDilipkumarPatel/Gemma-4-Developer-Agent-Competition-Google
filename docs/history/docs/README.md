# docs/

| Directory | Contents |
|---|---|
| [competition/](competition/) | The competition brief, the harness ground truth (HARNESS_README distilled), and the review of your Kaggle assets + submission bundle |
| [model/](model/) | The pinned checkpoint `gemma-4-31b-it-qat-w4a16-ct`: architecture, serving math on 4×L4, LoRA/QLoRA routes and traps |
| [harness/](harness/) | `swegemma` / `adk-submission` internals, sandbox lifecycle, tool semantics, submission engineering |
| [literature/](literature/) | Related work and the five theme deep-dives — the paper's backbone |
| [plan/](plan/) | The computational goal, the Kaggle notebook execution spec, and the CPython 3.13 wheel resolution |
| [plan/EXPERIMENT-LOG.md](plan/EXPERIMENT-LOG.md) | Every experiment, its inputs, status and result — the running record |
| [plan/ADAPTER-CANARY.md](plan/ADAPTER-CANARY.md) | The gating experiment on the training track, with a pre-registered reading |
| [plan/FRESH-START.md](plan/FRESH-START.md) | What we inherit from the v12 notebook, what is superseded, and the first three moves |
| [paper/](paper/) | Paper-track draft (≤3,000 words) and the verified bibliography |

**Reading order for a newcomer:** competition brief → harness ground truth → computational goal → notebook spec.

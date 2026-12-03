# A/B protocol — original vs current

## What the two trees actually are (read from the notebooks, not assumed)

| | ARM A — ORIGINAL | ARM B — CURRENT |
|---|---|---|
| source notebook | `gamma-mr-not-gamer (10)`, 2026-10-12 | `google-...-v6 (11)`, 2026-10-21 |
| score | **0.17 (2026-10-11)** | **never scored** |
| agent | **3-stage `SequentialAgent`** | **one `LlmAgent`** |
| install cell | Cell 90, from `gemma4-dev-submission` | Cell E1 rewires, E3/E5 patch |
| skill | repo-scout | repo-scout **+ `source` field** |
| shell | (as shipped) | **none** |
| LoRA | **none — Cell 44F is fully commented out** | none |

**Two findings that change the picture:**

1. **The 0.17 submission had no LoRA.** Cell 44F in the original notebook is commented out
   line by line. So 0.17 was reached by a 3-stage agent plus the skill, with no training at
   all. The LoRA work is not on the path to that number.
2. **The tree that scored is a 3-stage `SequentialAgent`, not a single agent.** Cell 90 asserts
   `"SequentialAgent" in root and "sub_agents/locate.yaml" in root` before it copies.
   So ARM B is a genuine architecture change away from the only tree with a score.

## The run

```
1   gamma(10) Cell 90   restore ARM A   (needs gemma4-dev-submission attached)
2   Cell AB1  ARM="A"   gate + fingerprint
3   Cell 67             panel, the 9 measurable TASK_IDS
4   Cell AB2  ARM="A"   archive -> arm_a/
5   v6(11) Cell E1      rewire to one agent
6   v6(11) Cell E3      evidence: one line per issue word
7   v6(11) Cell E5      skill returns source; prompt points at it
8   Cell AB1  ARM="B"   gate + fingerprint   (refuses if identical to A)
9   Cell 67             the same panel, the same TASK_IDS
10  Cell AB2  ARM="B"   archive -> arm_b/
11  Cell AB3            the comparison, in tasks
```

**Cell 67 overwrites `results_<task_id>/`**, so AB2 must run before you switch arms.

## The rule

| | |
|---|---|
| 1 task on the 58-task board | 1.724 pp |
| gap to #1 | 4.1 tasks |
| your own resubmit spread | 2.3 tasks |
| reported day drift on identical bytes | 2.9 tasks |

**Adopt only on >= 2 tasks.** Cell AB3 prints that verdict itself. Below 2, the panel cannot
separate the change from the leaderboard's own noise, and a submission would be a coin flip.

## If the arms tie

Prefer **ARM A**. It is the only tree with a measured score, and a one-agent rewrite has no
evidence behind it. `ParallelAgent` with tools is broken on the shipped ADK, so multi-agent
options are limited — but that does not make single-agent better, it only makes it untested.
# Kaggle run sheet — 1 November

Two notebooks, in this order. The first costs a minute and needs no GPU. The second is
~45 minutes.

---

## Step 1 — [final-gamma-4-GRADER.ipynb](final-gamma-4-GRADER.ipynb)  (~1 min, no GPU)

Run the setup cells the same way you always do (44 → 46c), then **Cell 111 at index 136**,
which prints the `swegemma` scoring source.

**Four things to look for in its output:**

| look for | what it decides |
|---|---|
| how `pytest_targets` is built | if it's the whole file, every unrelated test must pass and `requests` is hopeless; if it's the tests in `test_patch`, the problem is far smaller than we assumed |
| `fail_to_pass` / `FAIL_TO_PASS` | if it exists, the agent can be handed the exact test that must pass — worth more than ten arms of prompt work |
| the collection-error branch | it names the missing module, which tells us whether the 4 fastapi `exit 2` tasks are a dependency problem or our environment |
| whether the verdict uses Docker or subprocess | §4.1 says the Kaggle notebook uses a pip-less venv and the real scorer uses Docker — if so, our fastapi screens have been under-reporting |

**Paste the output. Do not run the panel before reading it.** If `FAIL_TO_PASS` exists, the
next arm changes completely.

---

## Step 2 — [final-gamma-4-G13-rich.ipynb](final-gamma-4-G13-rich.ipynb)  (~45 min)

Ten rich tasks, one change against everything measured so far:

```
configs/locate_sampling.yaml    thinking_level: low, thinking_budget: 512
sub_agents/locate.yaml          !include that file
edit, verify                    unchanged at 2048
```

**Run order**

```
96   X1B            skill
98   Cell 80        fix shapes
100  Cell 84        dotfile filter
102  Cell 86        atomic tool sync
110  Cell 93        test loop in edit
112  Cell 94        strip reproduction
114  Cell 96        issue text into edit
116  Cell 98        exit protocol
118  Cell 99        syntax firewall
120  Cell 102       context isolation
122  Cell 103       graph tools + submit
127  Cell 105       AST outline
129  Cell 112       ASYMMETRIC THINKING   <- the intervention
136  Cell 46        restart the server
152  Cell 83        PREFLIGHT  -> GO
154  Cell 87        ARM MANIFEST -> ARM: G13
156  Cell 67B       the panel, SCREEN, ~45 min
then Cell 78, Cell 101
```

**`ARM: G13` is the gate.** If it prints anything else, stop and send that line.

### The number that matters is not the score

Fifteen arms have all scored 5/10. **This run is not primarily about the score.**

| what to read | before | after (expected) |
|---|---|---|
| locate turn latency | 48–59 s | 10–15 s |
| locate total time | 180–240 s | 60–100 s |
| budget deaths | 1 (G3) | 0–1 |
| edited | 9/10 (G3) | 9–10/10 |

**If locate is genuinely 4× faster, the clock itself was the bottleneck for the five
targets, and that is the breakthrough.** If locate turns are still ~58 s, the thinking
budget is not what drives latency in this deployment and the whole line of reasoning
in Cell 112 is wrong — which is also worth knowing before another arm.

### Then look at the five targets

`rich_3470`, `rich_3521`, `rich_3782`, `rich_4079` have never resolved and mostly die with
**no patch at all**. If faster locate gets them to `edit_file`, their patches will appear in
Cell 101 and we finally see what the model writes when it reaches the file in time.

---

## If both go well

**[final-gamma-4-G14](final-gamma-4-G9.ipynb)** is registered but not built as a notebook: it
is G9's retry loop plus Cell 112's locate cut. **That is the configuration the loop has
never had** — G9 and G12 both ran the loop with a 240-second locate and therefore no second
iteration to spend. **Build it only after G13 shows the speed-up.**

---

## What has been settled, so you do not re-test it

| finding | evidence |
|---|---|
| Localisation is solved | 9 of 9 rich, 6 of 6 fastapi reached the correct file |
| The five-canary ceiling never moved | 15 arms, five tasks ever resolved |
| `thinking_level` is a depth governor | F2 removed it, thoughts ran to full budget at 60 s/turn, a canary died |
| `include_thoughts: false` does not buy latency | G12 kept the same four budget deaths as G9 |
| The retry loop improves a patch but cannot fit | G9: `rich_3052` 680 → 1,122 B, deaths 1 → 4 |
| Scratch files no longer leak | Cell 109 v2: 3 of 3 removed, and it is score-neutral |
| `requests` is unscoreable here | gold-equal patches scored zero; harness rewrites `conftest.py` |

**Do not spend a panel on:** graph tools (called 0 times in 20 tasks), grouped edits, the
minimal-patch taxonomy (already in Cell 80), or `thinking_level: medium` vs none.


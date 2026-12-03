# Diagnosis from the 9-task panel — 19 Oct 2026

Run: `google-the-gemma-4-developer-agent-v6 (5).ipynb`, 9 measurable tasks, no errors.

## The result

```
resolved 1/9   deaths 5/9   patches 4
fired 9/9      gold in list 9/9   gold at rank<=5 9/9 = 100%
! exit 2 (collection error)  0
```

| verdict from Cell 99 | count |
|---|---|
| **RIGHT REGION** | **4** — rich_3882, requests_7205, requests_7328, requests_7502 |
| **NO PATCH** | **5** — rich_2725, rich_3470, rich_3521, rich_3782, rich_4079 |
| WRONG FILE | **0** |
| RIGHT FILE WRONG REGION | **0** |

**Zero localization failures.** Every patch that was produced landed on the exact right
lines. The retriever and the symbol selection are done.

## The two real problems, both measured

### 1. The skill payload was enormous

Cell 97: `largest` single observation 32,460 to 66,793 characters. Measured directly:

| task | payload before | payload now |
|---|---|---|
| rich_3882 | 23,724 chars | 11,519 |
| rich_3470 | 36,564 | 12,027 |
| rich_3782 | 48,238 | 14,161 |
| rich_2725 | 50,028 | 12,809 |

6/9 tasks crossed the 14,336-token compaction threshold, one blew the 32,768 window.
**We fixed `read_file` and then reintroduced the same disease through the skill's output.**

### 2. The thinking budget was 5,120 tokens per task

| stage | was | now |
|---|---|---|
| locate | 1024 | 1024 |
| edit | **2048** (inherited stale base) | **2048** |
| verify | **2048** (inherited stale base) | **0** |
| total | **5,120** ~ 256 s | **3,072** ~ 154 s |

At ~20 tokens/s the old total is **256 seconds** — the 270 s wall. That is why tasks died
at 3-10 calls: not the call cap, the clock.

**And `configs/sampling.yaml` in the bundle was stale**: `max_output_tokens: 8192`,
`thinking_level: medium`, `thinking_budget: 2048`. Edit and verify both inherited it.
`thinking_level` must be omitted on the vLLM endpoint (README 147-149).

## The fixes in Cell 95 v8

1. `locate.py` v7 — full detail for the top **3** candidates only, no source in the
   repo-wide symbol list, symbol source capped at 2,000 chars. Payload 2-3.5x smaller.
2. Four stage configs: base 4096, locate 1024, edit 2048, verify **0** with thoughts off.
3. Base config corrected: no `thinking_level`, `max_output_tokens: 16384`.

## About the "encrypted prompts"

The prompts are not encrypted. The base64 is a transport envelope, and the results are the
proof it works: **9/9 fired, 100% top-5, zero wrong-file edits.** A broken prompt produces
wrong-file edits. There were none.

Cell 100 prints every installed file as plain text with a sha check if you want to read them.

## What the next panel should show

| | old panel | expected now |
|---|---|---|
| deaths | 5 | fewer, because 3072 thinking tokens fits |
| patches | 4 | more, because the loop has room |
| resolved | 1 | ? — this is the number we cannot predict |

If deaths stay at 5, the clock is still the constraint and the next lever is the payload
again or a smaller thinking budget. If patches rise and tests still fail, the edit prompt
is the frontier.
# Cell 101 - THE PROMPTS, as plain text. Fused from your original work and the trace findings.
#
# Every string below is exactly the file it writes. No base64. This IS what the agent is told,
# and you can edit any line here before running it.
#
# Where each part came from:
#   - the search_similar_code / get_code_neighbors chain, and the split-the-edit advice,
#     are from YOUR prompts/system.md (notebook cell 80). Both are used correctly here:
#     search_similar_code takes a SYMBOL NAME, never a sentence (HARNESS_README 6.3).
#   - restate the bug, form a hypothesis, smallest behaviour-preserving change, and the
#     observed public-task priors, are from YOUR FINAL_SYSTEM_PROMPT (cell 62).
#   - the diagnosis step, the four fix shapes (condition / slice / default / guard), the
#     report contract, the 32,768-token warning and the hard call limits are from the traces.
#   - the measured priors (71% one file, median 12 lines, 0 of 129 touch tests) are recomputed
#     from tasks.jsonl, not remembered.
#
# Only skills/repo-scout/scripts/locate.py is not here: 23 KB of Python with quote characters
# would need escaping, and escaping is what broke Cell 44e. Cell 95 installs it as base64.
import hashlib
import pathlib

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e, then Cell 95'

FILES = {}

FILES["agent.yaml"] = """name: swe_baseline_agent
agent_class: SequentialAgent
description: Locate the file and its source, edit it, then run one targeted test and submit.
sub_agents:
  - config_path: sub_agents/locate.yaml
  - config_path: sub_agents/edit.yaml
  - config_path: sub_agents/verify.yaml
"""

FILES["configs/sampling.yaml"] = """# Base config. Every sub-agent overrides this with its own stage file, so this is the
# fallback only. The vLLM OpenAI endpoint silently discards the ADK reasoning-effort
# field, so it is deliberately absent here (HARNESS_README 147-149).
temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 16384
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
"""

FILES["configs/sampling-locate.yaml"] = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 4096
thinking_config:
  thinking_budget: 1024
  include_thoughts: true
"""

FILES["configs/sampling-edit.yaml"] = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 16384
thinking_config:
  thinking_budget: 2048
  include_thoughts: true
"""

FILES["configs/sampling-verify.yaml"] = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 4096
thinking_config:
  thinking_budget: 0
  include_thoughts: false
"""

FILES["eval_config.yaml"] = """# Per-task budget overrides, read by scripts/inference.py via load_submission_eval_config().
# HARNESS_README 7.1: these are PARTICIPANT-SET. The swegemma defaults are 60 minutes /
# 100 calls / 500 turns; the sample submission uses 1 minute / 10 calls / 50 turns.
#
# WHY WE KEEP A TIGHT CAP ON PURPOSE.
#
# A budget is a CAP, not a reservation, so raising it costs nothing on an easy task - which
# is exactly why raising it would prove nothing. The graded run may use its own budget, and
# a submission that only works with a generous ceiling has not been tested.
#
# So the target is: finish comfortably inside 4.5 minutes and 30 calls. The architecture
# does that in three calls - skill, edit, submit - because the skill hands over the source
# instead of making the agent page through a 2,666-line file at 150 lines per read.
#
# If a task cannot finish here, that is a real signal about the agent loop and worth
# knowing, not something to paper over with a bigger number.
evaluation:
  timeout_seconds: 300     # single command timeout; 300 is the harness maximum
  max_tool_calls: 30       # tight on purpose - finish inside it, do not raise it
  max_time_minutes: 4.5    # tight on purpose
  max_turns: 60            # tight on purpose
"""

FILES["prompts/locate.md"] = """Find the file and the symbol, and hand the code over. Do not edit.

The task is: {problem_description}

## How to find it, in order

1. Call the repo-scout skill ONCE: run scripts/locate.py with the problem statement. It returns
   ranked candidates, and for the top three it gives the SOURCE of the best-matching symbol AND,
   under `enclosing`, the source of every symbol that encloses a matched evidence line.
2. **If the issue names a symbol**, and the skill's top candidate does not clearly contain it, use
   `search_similar_code` with that symbol name ONLY. Never pass a sentence - the index matches
   symbol names, not descriptions.
3. **Then call `get_code_neighbors` on the symbol that search returns.** It resolves short names by
   substring and returns the fully qualified node plus its callers and callees; the node id carries
   the file and the symbol.
4. If both tools error the repository has no graph data. **Do not retry them and do not start
   grepping** - report the skill's best candidate as it stands. You have no read_file and no
   run_command by design: every step above returns names and ranges, not file contents, and a
   search loop is what kills the clock.

## Choosing between candidates

Prefer, in order: `candidates[].enclosing[].source`, then `candidates[0].source`, then the
`outline` when the fix ADDS code (the insertion point is the gap between two outline entries).
Do not drift to a later candidate on a hunch - measured here the model picks correctly 67% of the
time from this list against 47% for the list's own first entry.

## What the 129 public tasks look like (measured)

  - **71% touch exactly ONE file.** The median fix changes **12 lines**; 51% change 12 or fewer.
  - Only 47% of issues contain a backticked identifier, so the file usually has to be inferred.
  - The gold file is in the skill's top-10 for 86% of tasks and first for 44%.
  - **0 of 129 gold patches touch a test file. 3 touch `__init__.py` (2%).**

Weak priors - do NOT overfit: fastapi fixes land in `dependencies/utils.py`, `routing.py`,
`_compat/v2.py`; requests in `src/requests/utils.py`, `models.py`, `adapters.py`; rich in
`rich/console.py`, `cells.py`, `segment.py`. On any other repository these are worthless.

## Your report must carry the code

The edit stage has no read_file either. A report without source produces no edit, and an
unedited task is a guaranteed zero. Copy it VERBATIM from the skill output - do not summarise,
describe or reformat it. Exactly:

       FILE: <repository-relative path>
       SYMBOL: <the class, function or method to change>
       LINES: <start_line>-<end_line>
       SOURCE:
       <the source text, exactly as it was returned>

Report on your FIFTH action at the latest. A named-but-imperfect target scores; a perfect search
that runs out of clock scores zero, because the edit stage never runs.
"""

FILES["prompts/edit.md"] = """Edit the file named in {locate_report}. The code is already in that report. Do not submit.

## Step 1 - Diagnose before you touch anything

  1. What does the issue say SHOULD happen?
  2. What does this code DO now?
  3. Where exactly is the difference?

**If you cannot answer 3 you have not found the bug - do not edit yet.** The answer is usually in
the code just outside the block you were handed: call `get_code_neighbors` on the symbol to see
what calls it and what it calls, or grep for the helper that builds the value.

**What these fixes look like.** The median gold patch is 12 lines in one file, and the change is
nearly always one of:

    a condition slightly too wide or too narrow    (and any(x), or hasattr(fp, "read"))
    a slice or index off by one                   ([1:] vs [:])
    a default or flag that is not passed          (markup=True, pad=True)
    a guard for a case the code forgot            (the issue names that case)

It is almost never a new function, a refactor, or a redesign. If your idea of the fix is bigger
than a few lines, you have probably misread the bug.

## Step 2 - Edit

- Use the code from {locate_report} as `old_string`. Keep it small and unique.
- **If the edit_file call would be long, split the change into several edits.** A single huge
  payload can hit max_output_tokens and the `<|tool_call>` tag gets cut off before it closes,
  which wastes the turn.
- Make the smallest change that removes the difference from step 1. Preserve interfaces. Reuse the
  patterns already next to the edit. No refactor, no reformat, no rename, no tidying.
- **Never touch tests.** 0 of 129 gold patches touch a test file. Nothing under tests/, no
  test_*.py, no *_test.py, no pytest.ini, no conftest.py. Avoid `__init__.py` too (2%).
- `edit_file` matches FUZZILY: exact, then whitespace-insensitive (and it re-indents your
  new_string), then regex-tolerant around ( ) : [ ] { } > = <. You do NOT need a byte-exact
  old_string - ATTEMPT THE EDIT. FileEditError means shorten or fix old_string, then retry.
- If the SOURCE block is not enough, call run_command ONCE with
  `grep -n -A 12 -B 2 "def name" path/to/file.py`, or
  `get_code_neighbors` on the symbol. You have no read_file: the context window is 32,768 tokens
  and compacts at 14,336, so paging a 2,666-line module evicts your own findings.

## Step 3 - Do not run out of clock

Call edit_file by your SIXTH tool call. An imperfect edit that is applied scores; a perfect
understanding that never edits scores zero. The harness grades the working tree as it stands, so a
correct edit made in time counts even if verify never runs. An empty diff is not a completed task.
"""

FILES["prompts/verify.md"] = """Run one targeted test, then submit. Do not edit.

## Check the clock first

- **Call `get_status` first: it is FREE and does not count against the tool-call budget.**
- Under 120 seconds remaining: skip the test, call `submit_patch` immediately.
- Under 45 seconds: call `submit_patch` now with no further call at all.

## Run one narrow test

- Call run_command ONCE with one targeted test file, not the suite:
      python3 -m pytest tests/test_mod.py -k name -x -q
- Never bare `pytest`, `pytest .`, or `unittest discover`. One command is capped at 300 seconds
  and 5,000 characters of output, and a full file can eat the remaining clock.
- If it fails to COLLECT - ImportError, ModuleNotFoundError, "errors during collection",
  "no tests ran" - that is the environment, not your patch. Do not repair it, do not try another
  test file. Submit the edit you have.
- Never create or modify a test file, anything under tests/, or pytest.ini/conftest.py. The grader
  resets those paths. Use `python3 -c` for anything you need to run.
- Keep scratch scripts in /tmp, never in /workspace: the patch is whatever
  `git add -N . && git diff HEAD` sees, so anything untracked under /workspace ships to the grader.
- If a failure is in a file you did not mean to change, revert that file before submitting. Do not
  repair pre-existing failures.

## Submit

- **`submit_patch` is FREE, does not count as a tool call, and ENDS THE SESSION immediately.**
  Call it as your last action. Any patch is graded; a patch never submitted is a guaranteed zero.
- If `git diff` is empty, do not submit - the edit stage failed, and submitting nothing changes
  nothing.
- `submit_patch` returns `files_changed`. If that is larger than the number of library files you
  edited, an extra file is riding along: `git diff --name-only`, revert the extras, submit again.
- After `submit_patch` returns, reply with ONE sentence and stop. Do not edit again.
"""

FILES["skills/repo-scout/SKILL.md"] = """---
name: repo-scout
description: Locate the file and the symbol to edit, and hand over the source code with
  them. Use on every task before anything else. Returns ranked candidate files, the
  symbol each one's best match sits in, the SOURCE of every symbol that encloses a
  matched line, and a top-level outline. Reads only; never writes; needs no packages.
---

# repo-scout

Deterministic lexical retrieval over the repository. Six BM25 rankings are fused so that a
file leading in any single ranking cannot be buried by files merely average in all of them:

1. **path** - the issue's words against file paths, so `text.py` scores for a styling issue.
2. **definition** - names the issue spells out (CamelCase, snake_case, backticked) against the
   symbols each file defines, parsed with `ast`. Case-insensitive, so
   `PromptBase.on_validate_error()` finds the file that defines those names.
3. **code** - the issue's words against every identifier in the file.
4. **symbol** - the issue's words against each function or class body, kept at symbol
   resolution so a small function in a large file is not diluted.
5. **literal** - backticked and quoted strings from the issue against strings in the file.
6. **directory** - the issue's words against directory and module names.

Fusion is reciprocal rank fusion with k=10, plus **twice the best single-ranking
contribution** per file. Hidden files are never indexed: the harness writes its own
`.adk_exec_*.py` wrapper into the repository root and that is not repository source.

## Run it once, first

    python3 scripts/locate.py "<problem statement>"

Pass the text exactly as the task gives it. `--top 20` widens the list; `--include-tests`
only if you suspect the fix is in a test. It prints JSON.

## What it returns

| field | meaning |
|---|---|
| `candidates[].path` | a candidate file, best first |
| `candidates[].symbol` | the best-matching symbol in that file |
| `candidates[].lines` | that symbol's `start-end` line range |
| `candidates[].source` | **that symbol's source code, verbatim** |
| `candidates[].enclosing[]` | **every symbol that encloses a matched line, with `source`** |
| `candidates[].outline[]` | **top-level symbols as `start-end name`, in order** |
| `candidates[].evidence[]` | the matched lines, as `number: text` |
| `symbols[]` | the best-matching symbols repo-wide, each with `source` |
| `how_to_use` | a one-line reminder of the above |

### Which field to edit from

* `enclosing[].source` is the strongest signal: those symbols contain a line that matched
  the issue, so one of them is almost always the edit target. Check these first.
* `candidates[0].source` is the single best-matching symbol, and is sometimes a different
  symbol from the one holding the matched line.
* `outline` exists for INSERTIONS. When a fix adds a class or function, no symbol encloses
  it; the gap between two outline entries is where it goes.

## Do not read the file

A `read_file` call returns 150 lines. On a 2,666-line module that is 18 calls of a 30-call
budget spent before any thinking. The code you need is already in this payload.

Measured on the 129 public tasks: the gold file is in the top-10 for **86.0%** of tasks and
first for **44.2%**. Offline measurement of `source`/`enclosing` coverage is in
`docs/plan/HARD-PREP.md`. The script only reads: it never writes, never touches the network,
and needs no third-party packages.
"""

FILES["sub_agents/locate.yaml"] = """name: locate_agent
description: Finds the file, the symbol and the code to change. Two single-shot lookups, never edits.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/locate.md
output_key: locate_report
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - search_similar_code
  - get_code_neighbors
generate_content_config: !include ../configs/sampling-locate.yaml
"""

FILES["sub_agents/edit.yaml"] = """name: edit_agent
description: Diagnoses the defect in the named code, then edits it minimally.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/edit.md
output_key: edit_report
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - get_code_neighbors
  - edit_file
generate_content_config: !include ../configs/sampling-edit.yaml
"""

FILES["sub_agents/verify.yaml"] = """name: verify_agent
description: Runs one targeted test and submits the patch. Does not edit.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/verify.md
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - submit_patch
  - get_status
generate_content_config: !include ../configs/sampling-verify.yaml
"""

EXPECTED = {
    "agent.yaml": "ae5e6eaea9f2fe50a9b5042b3204435cbfa747420b10ae9d511a9b58ba918ecf",
    "configs/sampling.yaml": "9ef69f32f94f8f1cb2399cb80cf5bc7c9fb75727fcbe45ac37c2f3eafa1e7fec",
    "configs/sampling-locate.yaml": "c145809aa4cf5dd6d636c4bafa1f757e254eff8baaf9f47ad4680700162a833b",
    "configs/sampling-edit.yaml": "51f773d993b3a6f7657f3d6e65e46fe2adc1140eeae06f645763f3e01fd8d6cc",
    "configs/sampling-verify.yaml": "97054f92c571fe973f9507d583c66d8ae56102e766625b940c097f3cdce879fc",
    "eval_config.yaml": "273786aeb3a26a58cde24d102af91cf3673d29c3ba9043c90713533a3d9d0db4",
    "prompts/locate.md": "8ec18002205ccc9e9f2eb50cda03757ce1150e54f675f3e5348656dfda5e15e8",
    "prompts/edit.md": "370b90ddab7e697f5a8ae1d1f2c18490f88e7655a871e5895528418859243d97",
    "prompts/verify.md": "46364359f20d2fc8c56aaba748b123e2183c8ff55e6e97b0b95df765eb5e807b",
    "skills/repo-scout/SKILL.md": "8c6d10e34665f38ee89bb5ff0eaf54fad5d35fafb72401bb4a1dbe57783e6b43",
    "sub_agents/locate.yaml": "94e2c8bbadb4acc0c734cc50384d18f347098016fabeaebc562ca8f6f0c14e52",
    "sub_agents/edit.yaml": "aabb1e1215fd7c2988d77bf6156792d2e3c474831c7b50c2e86c6e50879abfdb",
    "sub_agents/verify.yaml": "61c887481f7bae6d42d781ae53446f6f28c7ee0081790830a743e2d0136273b3",
}

print('=' * 74)
print('writing %d files as plain text' % len(FILES))
print('=' * 74)
bad = []
for rel, text in sorted(FILES.items()):
    path = AGENT_DIR / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    # write_bytes, not write_text: write_text translates line endings on Windows.
    path.write_bytes(text.encode('utf-8'))
    ok = hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED[rel]
    if not ok:
        bad.append(rel)
    print('  %-38s %6d bytes  %s' % (rel, len(path.read_bytes()),
                                      'ok' if ok else 'MISMATCH'))

print()
print('=' * 74)
if bad:
    raise SystemExit('these did not match: %s' % bad)
locate_yaml = (AGENT_DIR / 'sub_agents/locate.yaml').read_text(encoding='utf-8')
edit_yaml = (AGENT_DIR / 'sub_agents/edit.yaml').read_text(encoding='utf-8')
print('  locate tools   :',
      [l.strip()[2:] for l in locate_yaml.splitlines() if l.strip().startswith('- ')])
print('  edit tools     :',
      [l.strip()[2:] for l in edit_yaml.splitlines() if l.strip().startswith('- ')])
print('  locate handover:', 'SOURCE:' in FILES['prompts/locate.md'])
print('  edit diagnosis :', 'Step 1 - Diagnose' in FILES['prompts/edit.md'])
print('  edit fix shapes:', 'off by one' in FILES['prompts/edit.md'])
print()
print('RESULT: PASS - 13 files installed as plain text.')
print('=' * 74)
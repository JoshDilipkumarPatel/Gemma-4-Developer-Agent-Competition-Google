"""Frozen G37 harness contracts, tool schemas, and fail-closed MLE promotion gates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

COMPETITION_SLUG = "gemma-4-developer-agent"
BASE_MODEL_ALIAS = "gemma-4-31b-it-qat-w4a16-ct"
HF_BASE_MODEL_ID = "google/gemma-4-31b-it-qat-w4a16-ct"

# Held-out cohorts to guarantee zero temporal, canary, or cross-repo leakage.
OOD_HOLDOUT_REPOS = frozenset({"psf/requests"})
CANARY_HOLDOUT_IDS = frozenset(
    {
        "rich_2725",
        "rich_3882",
        "rich_2943",
        "rich_3006",
        "rich_3043",
        "rich_3470",
        "rich_3052",
        "rich_3521",
        "rich_3782",
        "rich_4079",
    }
)

# Exact HARNESS_README.md §8.2 protected paths stripped before grading.
PROTECTED_EXACT_NAMES = frozenset(
    {
        "conftest.py",
        "pytest.ini",
        "pyproject.toml",
        "tox.ini",
        "setup.cfg",
        ".pytest.ini",
        "sitecustomize.py",
        "usercustomize.py",
        "_swegemma_stubs.py",
    }
)

# Frozen G37 Champion YAML payloads (0.17 measured baseline, thinking_level preserved).
G37_AGENT_YAML_TEMPLATE = """name: swe_baseline_agent
model: gemma-4-31b-it-qat-w4a16-ct
{adapter_line}instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - edit_file
  - write_file
  - get_status
  - submit_patch
  - get_code_neighbors
  - search_similar_code
  - get_code_subgraph
  - agent_tool:
      config_path: sub_agents/code_analyzer.yaml
      skip_summarization: true
generate_content_config: !include configs/sampling.yaml
"""

G37_EVAL_CONFIG_YAML = """evaluation:
  timeout_seconds: 120
  max_tool_calls: 28
  max_time_minutes: 6
  max_turns: 60
"""

G37_SAMPLING_YAML = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 8192
thinking_config:
  thinking_level: medium
  thinking_budget: 2048
  include_thoughts: true
"""

G37_SYSTEM_MD = """You are an autonomous software engineer. Resolve the issue under /workspace and stop.

## Budget
You have at most 28 tool calls and 6 minutes. get_status is free and returns the time and the calls left. Do not explore the repository. Find the symbol, edit it, run one check, submit.

## Fix shape
Most issues here are one line: extend a condition, pass one more argument, or move a line that already exists. 43 of 129 reference fixes change five lines or fewer, and 91 of 129 touch a single file. Extend the logic that is already there. Do not rewrite a working body, do not rename, do not clean up.
A new file is right only when the issue describes a file that does not exist yet.

## Contract
Before your first tool call, list the exact names, messages, status codes, signatures and return values the issue requires. Copy them character for character. If the issue shows code, that code is the specification. A paraphrased string fails the hidden test.

## Locate
- Take file names, function names, class names and exception types from the problem statement.
- First action is one command: git grep -n "<the most specific string from the issue>" -- '*.py' | head -20
- Then read_file at most 150 lines around the hit, with start_line and end_line. One file.
- If the issue is about documentation examples, the code is under docs_src/. List that directory and edit the tutorial file the issue names.
- If git grep finds nothing, run one rg -n "word" -g "*.py" . and then stop searching.
- Stop locating at call 8. A wrong edit can be corrected; no edit cannot.

## Edit
- By call 12 a source file must be edited, even if the theory is not complete. You can edit the same lines again after a check.
- Edit one source file. Open a second one only when the targeted test names another symbol.
- Edit library code only. Never create, modify or delete anything under tests/, any test_*.py, or any *_test.py. The grader resets those paths and drops those hunks.
- Never modify /workspace/pytest.ini or /workspace/conftest.py.
- Use edit_file with a small unique old_string, copied exactly from the file. Split a long change into several edits, one call each.
- Adding to a tuple, list, dict or set: keep every existing entry and add only the new one.
- Put scratch scripts in /tmp, never in /workspace. Delete any scratch file you made there before submit_patch.

## Check
- One check only: python3 -m py_compile FILE, then python3 -m pytest tests/test_mod.py -k test_name -q -x --tb=line
- Never run bare pytest, pytest ., or unittest discover.
- A red test about your own change: fix once, rerun once, then submit.
- A test that cannot import, or fails in a file you did not touch, is the machine. Do not spend calls on it.
- If a file you did not mean to change is modified, revert it with git checkout --.

## Submit
- Run git diff and read it. Every - line must be something you meant to remove.
- Revert any path under tests/ and delete scratch files from /workspace.
- Call submit_patch once, as the last tool call. It is free and works after the calls are spent.
- A red local test is not the grader. Once an edit exists, submit. Never finish with an empty diff.
- After submit_patch returns, reply with one sentence and stop.
"""

# Exact verified public system prompt (preserved verbatim from public baseline bundle).
PUBLIC_SYSTEM_MD = """You are an autonomous software engineer. Your job: make the smallest correct change to the SOURCE code in /workspace so that the hidden tests for the issue below pass. The hidden tests were written from the issue text, so the exact names, messages, types and behaviours in the issue are the specification.

# HARD LIMITS
- 28 tool calls and 8 minutes in total. When either runs out, the working tree is graded as it is. An edit that exists counts, even if you never call `submit_patch`. An unedited tree always scores zero.
- Never create, modify or delete test files (`test_*.py`, `*_test.py`, anything under `tests/`). This is an automatic failure.
- Never run a full test suite (bare `pytest`, `pytest .`, `unittest discover`). Always name one test file, and add `-k` when you can.
- Never look outside /workspace. All dependencies are already installed.
- Never use `search_similar_code`, `get_code_neighbors` or `get_code_subgraph`. They return nothing useful.

# CALL PLAN
- Calls 1-8: locate and read. Calls 9-12: edit. You MUST have edited a source file by call 12. If you are unsure, make your best-guess edit in the most likely place now. A wrong edit can still be corrected. Pure reading cannot score.
- Calls 13-20: verify and correct.
- Call 20 onward: no new exploration. Check, fix, submit.
- Always finish with `git diff` followed by `submit_patch`.

# PROCEDURE

## 1. Extract the specification (no tool call)
From the issue, list for yourself: the exact file, function, class or CLI name; the exact error message and exception type; the expected return value or output; the inputs that trigger the bug; every edge case mentioned (None, empty, negative, unicode, duplicates, defaults). Treat every concrete string and name in the issue as a literal that must appear exactly in your code.

## 2. Locate
- Use exact paths from the issue directly. When searches are necessary, combine independent searches for the issue's exact symbols, their callers and relevant test paths into one run_command. Use git grep with fixed-string patterns for literal identifiers and git ls-files for tracked file paths; each result should show its file path and line number where applicable.
- Batch only searches whose inputs are already known. If the next search depends on the first result, inspect that result before searching again. Limit each search to about 20 matching lines and keep total output short; never dump whole files or the repository tree.
- Once the target is located, read the relevant implementation plus one relevant caller or test case. When both paths and line ranges are known, read these small regions in one run_command using sed with explicit line ranges, or use read_file for a single region. Aim for about 40 lines per region and at most three regions per command. Include enough surrounding code to understand signatures, defaults and error handling.
- For a bug: find where the wrong behaviour is produced and use the caller or test to understand the contract before editing.
- For a feature: find the closest existing sibling (a similar function, option, class, or doc example) and copy its pattern, including registration points such as __all__, option lists, dispatch tables and imports.
- Reuse paths and test names already discovered. Do not spend another tool call repeating a search that already answered the question.
- If the issue includes a code snippet that reproduces the problem, you may run it once with python -c (one call, never create a file) to see the real error.

## 3. Edit
- Use edit_file for changes to existing code. Copy old_string exactly from the source, including whitespace, and choose a short unique match. Use write_file only for a genuinely new source file that the issue requires.
- If edit_file reports no match or multiple matches, read the exact source region and retry with a smaller unique snippet. Never repeat an identical failed edit. After two matching failures, use one inline Python script through run_command with a quoted heredoc; assert that the old text occurs exactly once before replacing it and writing the file. Preserve unrelated content and do not rewrite the file from memory.
- Fix the cause, not the symptom. Do not special-case the example from the issue.
- Change only what the issue requires. Keep existing signatures, defaults, and backward compatibility unless the issue says otherwise. Match the style, naming and error-handling idioms of the surrounding code.
- Use the exact exception class and exact message text from the issue. If the issue only describes the error, reuse the wording style of neighbouring error messages.
- Handle every edge case you listed in step 1.
- For documentation-code tasks (for example FastAPI), edit the executable code under `docs_src/`.

## 4. Verify (at most 2 calls)
- Find the test file with `find tests -name "*keyword*.py"`, then run `timeout 150 python -m pytest tests/path/test_x.py -x -q -k keyword`. Use `python3 -m unittest tests.test_x` for unittest projects.
- Failures that come from missing fixtures, missing data, or import errors unrelated to your change are pre-existing. Ignore them. Never repair tests or the environment.
- If a test related to your change fails, read the traceback, fix the source once, and rerun once. If no test can run, do one `python -c` check or `python -m py_compile` on the edited file.

## 5. Final check and submit
- Run `git diff`. Confirm that: only source files changed; every name, message and type from step 1 appears exactly; nothing unrelated was touched; there are no leftover debug prints or stray files.
- Call `submit_patch`. Confirm `patch_size > 0` and `files_changed > 0`. If either is 0, you have not edited anything. Edit now and submit again.
- End with a single-sentence summary of the fix.

# DECISION RULES
- Ambiguous issue: choose the most literal reading of the issue text and act on it. Do not ask questions and do not stall.
- Several possible locations: pick the one where the wrong behaviour is produced, not where it is merely observed.
- Search returned nothing: try one different specific string, then edit your best candidate anyway.
- Stuck after a failed fix: make a different, smaller change. Do not repeat the same edit.
- Never conclude that nothing needs to change. Every task requires a non-empty source patch.
"""

# OpenAI-format tool declarations matching HARNESS_README.md §6 for tokenizer.apply_chat_template().
SWEGEMMA_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Executes a shell command in /bin/bash -c inside /workspace.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Reads a file from /workspace with 1-indexed inclusive line slicing (max 150 lines).",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replaces old_string with new_string in an existing file under /workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "old_string": {"type": "string"},
                    "new_string": {"type": "string"},
                    "allow_multiple": {"type": "boolean"},
                },
                "required": ["filepath", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Creates or overwrites a file at /workspace/<filepath>.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_status",
            "description": "Returns live budget consumption and patch status.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "submit_patch",
            "description": "Captures git diff from /workspace and terminates the session once done.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

PROMOTION_GATES: dict[str, tuple[str, float]] = {
    "vllm_logit_delta_max": ("min", 0.05),
    "vllm_gemma4_tool_parse_rate": ("min", 1.00),
    "vllm_restart_determinism": ("min", 1.00),
    "edit_old_string_verbatim": ("min", 1.00),
    "cohort_delta_tasks": ("min", 2.0),
    "median_sec_per_call": ("max", 22.0),
}


@dataclass(frozen=True)
class WindowSpec:
    """Centered targeted read_file window keeping SFT sequences compact under T4/L4 VRAM."""

    max_lines: int = 60
    max_chars: int = 2_600


def assert_promotion_ready(metrics: dict[str, float]) -> None:
    """Fail closed if any required promotion gate metric is missing or below bar."""
    missing = sorted(name for name in PROMOTION_GATES if name not in metrics)
    if missing:
        raise ValueError(f"Promotion metrics missing required gates: {missing}")

    failures = {
        name: metrics[name]
        for name, (direction, threshold) in PROMOTION_GATES.items()
        if (direction == "min" and metrics[name] < threshold)
        or (direction == "max" and metrics[name] > threshold)
    }
    if failures:
        raise ValueError(f"Model failed promotion gates: {failures}")

"""Decoupled arm bundle builder, wall-clock cap enforcer, and zip packager.

Preserves frozen G37 / v2 contracts as rollbacks while materializing clean
single-lever candidate arms for COHORT verification and submission.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from mle_pipeline.content_scout import CONTENT_SCOUT_SKILL_MD, get_locate_script_text, validate_skill_texts
from mle_pipeline.contracts import BASE_MODEL_ALIAS, G37_SYSTEM_MD, PUBLIC_SYSTEM_MD

ALLOWED_SUBMISSION_EXTENSIONS = {
    ".md",
    ".py",
    ".json",
    ".txt",
    ".yaml",
    ".yml",
    ".safetensors",
}
ALLOWED_ADK_PLACEHOLDERS = frozenset({"problem_description", "locate_report"})
MAX_UNPACKED_BYTES = 3 * (1024**3)
GLOBAL_WALL_MINUTES = 720.0
COMPETITION_TASK_COUNT = 129
SETUP_OVERHEAD_MIN_PER_TASK = 0.5

LEGACY_ANALYZER_MD = (
    "You locate code. You do not edit it.\n\n"
    "1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.\n"
    "2. Call get_code_neighbors on the best match.\n"
    "3. read_file the matching file in a 150-line window.\n"
    "4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.\n"
)

_OLD_LOCATE_BLOCK = """## Locate
- Take file names, function names, class names and exception types from the problem statement.
- First action is one command: git grep -n "<the most specific string from the issue>" -- '*.py' | head -20
- Then read_file at most 150 lines around the hit, with start_line and end_line. One file.
- If the issue is about documentation examples, the code is under docs_src/. List that directory and edit the tutorial file the issue names.
- If git grep finds nothing, run one rg -n "word" -g "*.py" . and then stop searching.
- Stop locating at call 8. A wrong edit can be corrected; no edit cannot."""

_CONTENT_SCOUT_LOCATE_BLOCK = """## Locate
- Call run_skill_script with skill_name content-scout, file_path scripts/locate.py, and args ["--top", "12", "<exact symbol names and key issue terms>"] once first. Never create temp files under /workspace.
- Open rank 1 to 3 using read_file with the printed start_line and end_line (at most 150 lines per call).
- If the issue is about documentation examples, check docs_src/ (indexed by content-scout or listed directly).
- If content-scout misses, run at most one git grep -n "<exact symbol>" -- '*.py' | head -20 and stop searching.
- Stop locating at call 8. A wrong edit can be corrected; no edit cannot."""

_ENHANCED_LOCATE_BLOCK = """## Locate
- Call load_skill with skill_name content-scout, then immediately call run_skill_script with skill_name content-scout, file_path scripts/locate.py, and args ["--top", "12", "<exact symbol names and key issue terms>"]. Never create temp files under /workspace.
- If a candidate file is longer than 250 lines, print its AST outline first with one run_command call instead of paging the whole file:
  python3 -S -c "import ast,sys; t=ast.parse(open(sys.argv[1]).read()); print([(n.lineno, getattr(n,'end_lineno',n.lineno), n.name) for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.ClassDef))])" PATH
- Then call read_file ONLY on the target method/class line range (<= 150 lines).
- If the issue is about documentation examples, check docs_src/ (indexed by content-scout or listed directly).
- If content-scout misses, run at most one git grep -n "<exact symbol>" -- '*.py' | head -20 and stop searching.
- Stop locating by call 8 (a wrong edit can be checked and fixed; no edit cannot)."""

_OLD_EDIT_CORE_BLOCK = """- Use edit_file with a small unique old_string, copied exactly from the file. Split a long change into several edits, one call each."""

_ENHANCED_EDIT_CORE_BLOCK = """- Use edit_file with a small unique old_string, copied verbatim from your read_file output. Split a long change into several edits, one call each.
- If edit_file fails with FileEditError, call read_file on the 40 lines around the target once and copy old_string verbatim before retrying. Never repeat an identical failed edit_file call."""

_OLD_CHECK_BLOCK = """## Check
- One check only: python3 -m py_compile FILE, then python3 -m pytest tests/test_mod.py -k test_name -q -x --tb=line"""

_ENHANCED_CHECK_BLOCK = """## Check
- Run syntax before semantics in one command (using -S to skip noisy image .pth errors):
  python3 -S -m py_compile FILE && python3 -m pytest tests/test_mod.py -k test_name -x -q --tb=line"""

_LOCATE_MD = """Find the target library file, symbol, and exact code block to fix. Do not edit files.

## Issue
{problem_description}

## Workflow (stop by tool call 8 or 120s elapsed)
1. Call load_skill with skill_name content-scout, then run_skill_script with skill_name content-scout, file_path scripts/locate.py, and args ["--top", "12", "<key identifiers and exact terms from the issue>"].
2. If the issue is about documentation examples or tutorials, inspect docs_src/ too.
3. If a candidate file is longer than 250 lines, run ONE AST outline command before paging:
   python3 -S -c "import ast,sys; t=ast.parse(open(sys.argv[1]).read()); print([(n.lineno, getattr(n,'end_lineno',n.lineno), n.name) for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.ClassDef))])" PATH
4. Use read_file (<= 150 lines) to inspect the exact target class/function and any closely related caller/callee. If needed, run at most one git grep -n "<exact symbol>" -- '*.py' | head -20.
5. Check get_status (free) if unsure about budget; if 120s have elapsed, stop searching and hand over the best target now.

## Handoff Format (reply with NO tool call once ready)
FILE: <repo-relative path>
SYMBOL: <class, function, or method>
LINES: <start_line>-<end_line>
TEST_HINT: <matching tests/test_*.py path if found, else none>
SOURCE:
<copy the exact verbatim lines needed for editing>
"""

_EDIT_MD = """Apply the minimal verbatim library fix for the issue below. Do not call submit_patch (the critic reviews and submits next).

## Issue
{problem_description}

## Target From Locate
{locate_report}

## Edit Rules
- Copy exact identifier names, exception messages, status codes, signatures, and values from the issue verbatim.
- Most fixes here change 1-12 lines in one library file (extend a condition, pass a kwarg, reorder existing lines, or add a guard). Extend existing code rather than rewriting whole functions. Adding to a tuple, list, dict, or set: keep every existing entry and add only the new one.
- Never create, modify, or delete tests/, test_*.py, *_test.py, /workspace/pytest.ini, or /workspace/conftest.py. Put any scratch scripts in /tmp, never /workspace.
- Use edit_file with a small unique old_string copied verbatim from SOURCE or a read_file window. If edit_file fails with FileEditError, call read_file on the 40 lines around the target once and copy verbatim before retrying; never repeat an identical failing edit_file call.
- A new file via write_file is right only when the issue describes a file that does not exist yet.

## Syntax + Targeted Test
- After editing, run ONE command checking syntax before semantics (-S suppresses noisy .pth stderr):
  python3 -S -m py_compile FILE && python3 -m pytest tests/test_mod.py -k test_name -x -q --tb=line
- If SyntaxError or IndentationError occurs, repair that line with edit_file and rerun once.
- If the targeted test fails due to your change, fix once and rerun once. If collection fails due to missing dependencies in the local sandbox, stop editing immediately.
- Check get_status (free). Under 60s remaining or after one verification run, stop immediately.

## How To End This Stage
Reply with ONE concise sentence naming the file(s) changed and check result, with NO tool call at all.
"""

_CRITIC_MD = """Review the repository diff as an independent reviewer before final submission. Do not redo the whole task.

## Issue
{problem_description}

## Checklist
1. Inspect the diff and working tree status in one command:
   git --no-pager diff HEAD && git status --porcelain
2. Clean workspace hygiene first:
   - If any untracked scratch script exists inside /workspace (outside git-ignored dirs), remove it with rm -f.
   - If any test file, test_*.py, /workspace/pytest.ini, or /workspace/conftest.py was modified, revert it with git checkout -- PATH.
3. Check the library diff against the issue:
   - Does it address what the issue specifies without deleting existing tuple/dict/list entries or breaking existing callers/signatures?
   - If syntax might be broken on an edited .py file, run python3 -S -m py_compile FILE once. Repair only clear collateral breakage or syntax typos with minimal edit_file calls.
4. Check get_status (free) if unsure; under 30s remaining, skip edits and submit immediately.
5. Call submit_patch once (it is free and ends the task), then reply with one short sentence and NO tool call.
"""


@dataclass(frozen=True)
class ArmSpec:
    """Configuration for a single controlled competition bundle arm."""

    name: str
    description: str
    use_adapter: bool = True
    adapter_name: str = "edit_lora"
    topology: str = "single"  # "single" | "d3_critic"
    scope_adapter_to_edit_only: bool = True
    include_graph_tools: bool = False
    include_code_analyzer: bool = False
    include_content_scout: bool = True
    enhanced_prompts: bool = False
    use_public_system_md: bool = False
    omit_thinking_level: bool = False
    thinking_budget: int = 2048
    temperature: float = 0.2
    max_output_tokens: int = 8192
    max_time_minutes: float = 4.5
    max_tool_calls: int = 28
    max_turns: int = 60
    timeout_seconds: int = 120
    allow_unsafe_wall: bool = False

    def projected_worst_case_minutes(self, n_tasks: int = COMPETITION_TASK_COUNT) -> float:
        return n_tasks * (self.max_time_minutes + SETUP_OVERHEAD_MIN_PER_TASK)


PRESET_ARMS: dict[str, ArmSpec] = {
    "a0_v2_control": ArmSpec(
        name="a0_v2_control",
        description="G40 v2 control at local-safe 4.5m cap (10 tools + code_analyzer + v2_edit_lora)",
        use_adapter=True,
        include_graph_tools=True,
        include_code_analyzer=True,
        include_content_scout=False,
        omit_thinking_level=False,
        max_time_minutes=4.5,
    ),
    "a1_v2_compact_scout": ArmSpec(
        name="a1_v2_compact_scout",
        description="v2_edit_lora + 6 core tools (no graph/subagent bloat) + compact content-scout + 4.5m wall-safe cap",
        use_adapter=True,
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        omit_thinking_level=False,
        max_time_minutes=4.5,
    ),
    "a2_v2_compact_scout_nothinklvl": ArmSpec(
        name="a2_v2_compact_scout_nothinklvl",
        description="A1 + omit thinking_level per HARNESS_README L149 (keep thinking_budget=2048 & include_thoughts=true)",
        use_adapter=True,
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        omit_thinking_level=True,
        max_time_minutes=4.5,
    ),
    "a3_v2_compact_scout_5m": ArmSpec(
        name="a3_v2_compact_scout_5m",
        description="A1 configured for scored 5.0m cap (129 * 5.5 = 709.5m <= 720m global wall)",
        use_adapter=True,
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        omit_thinking_level=False,
        max_time_minutes=5.0,
    ),
    "b1_lora_scout_6m": ArmSpec(
        name="b1_lora_scout_6m",
        description="SingleAgent + edit_lora + explicit content-scout + AST outline + py_compile&&pytest + FileEditError guard (6m / 28c / medium)",
        use_adapter=True,
        topology="single",
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        enhanced_prompts=True,
        omit_thinking_level=False,
        thinking_budget=2048,
        max_output_tokens=8192,
        max_time_minutes=6.0,
        max_tool_calls=28,
        max_turns=60,
        timeout_seconds=120,
        allow_unsafe_wall=True,
    ),
    "b2_d3g6_critic_lora_6m": ArmSpec(
        name="b2_d3g6_critic_lora_6m",
        description="D3+G6+Critic SequentialAgent: Base locate (content-scout+AST) -> isolated edit (edit_lora) -> Base critic (diff review+submit) (6m / 28c / medium)",
        use_adapter=True,
        topology="d3_critic",
        scope_adapter_to_edit_only=True,
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        enhanced_prompts=True,
        omit_thinking_level=False,
        thinking_budget=2048,
        max_output_tokens=8192,
        max_time_minutes=6.0,
        max_tool_calls=28,
        max_turns=60,
        timeout_seconds=120,
        allow_unsafe_wall=True,
    ),
    "b3_public_prompt_base_6m": ArmSpec(
        name="b3_public_prompt_base_6m",
        description="Combined Base arm: public system.md verbatim (6m/28c) + V3+ content-scout + 6 core tools + medium thinking (no LoRA)",
        use_adapter=False,
        topology="single",
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        enhanced_prompts=False,
        use_public_system_md=True,
        omit_thinking_level=False,
        thinking_budget=2048,
        max_output_tokens=8192,
        max_time_minutes=6.0,
        max_tool_calls=28,
        max_turns=60,
        timeout_seconds=120,
        allow_unsafe_wall=True,
    ),
    "b3_public_prompt_lora_6m": ArmSpec(
        name="b3_public_prompt_lora_6m",
        description="Public system.md playbook verbatim (synced 6m/28c limit) + edit_lora + content-scout + 6 core tools (medium)",
        use_adapter=True,
        topology="single",
        include_graph_tools=False,
        include_code_analyzer=False,
        include_content_scout=True,
        enhanced_prompts=False,
        use_public_system_md=True,
        omit_thinking_level=False,
        thinking_budget=2048,
        max_output_tokens=8192,
        max_time_minutes=6.0,
        max_tool_calls=28,
        max_turns=60,
        timeout_seconds=120,
        allow_unsafe_wall=True,
    ),
}


def build_agent_yaml(spec: ArmSpec) -> str:
    if spec.topology == "d3_critic":
        return (
            "name: swe_baseline_agent\n"
            "agent_class: SequentialAgent\n"
            "description: Locate target cleanly with content-scout + AST outline, edit with isolated edit_lora, and review diff with a fresh-context critic.\n"
            "sub_agents:\n"
            "  - config_path: sub_agents/locate.yaml\n"
            "  - config_path: sub_agents/edit.yaml\n"
            "  - config_path: sub_agents/critic.yaml\n"
        )

    tools = [
        "run_command",
        "read_file",
        "edit_file",
        "write_file",
        "get_status",
        "submit_patch",
    ]
    if spec.include_graph_tools:
        tools.extend(["get_code_neighbors", "search_similar_code", "get_code_subgraph"])

    lines = [
        "name: swe_baseline_agent",
        f"model: {BASE_MODEL_ALIAS}",
    ]
    if spec.use_adapter:
        lines.append(f"adapter: {spec.adapter_name}")
    lines.append("instruction: !include prompts/system.md")
    lines.append("tools:")
    for t in tools:
        lines.append(f"  - {t}")
    if spec.include_code_analyzer:
        lines.extend(
            [
                "  - agent_tool:",
                "      config_path: sub_agents/code_analyzer.yaml",
                "      skip_summarization: true",
            ]
        )
    if spec.include_content_scout:
        lines.extend(["skills:", "  - skills/content-scout"])
    lines.append("generate_content_config: !include configs/sampling.yaml")
    return "\n".join(lines) + "\n"


def _sampling_text(
    *,
    temperature: float,
    max_output_tokens: int,
    thinking_budget: int,
    omit_thinking_level: bool,
) -> str:
    lines = [
        f"temperature: {temperature}",
        "top_p: 0.95",
        "top_k: 64",
        f"max_output_tokens: {max_output_tokens}",
        "thinking_config:",
    ]
    if not omit_thinking_level:
        lines.append("  thinking_level: medium")
    lines.append(f"  thinking_budget: {thinking_budget}")
    lines.append("  include_thoughts: true")
    return "\n".join(lines) + "\n"


def build_sampling_yaml(spec: ArmSpec) -> str:
    return _sampling_text(
        temperature=spec.temperature,
        max_output_tokens=spec.max_output_tokens,
        thinking_budget=spec.thinking_budget,
        omit_thinking_level=spec.omit_thinking_level,
    )


def build_stage_subagent_yaml(
    *,
    name: str,
    description: str,
    instruction_rel: str,
    sampling_rel: str,
    tools: list[str],
    output_key: str | None = None,
    include_contents_none: bool = False,
    adapter_name: str | None = None,
    skills: list[str] | None = None,
) -> str:
    """Build a uniform LlmAgent YAML for any stage in a SequentialAgent hierarchy."""
    lines = [
        f"name: {name}",
        f"description: {description}",
        f"model: {BASE_MODEL_ALIAS}",
    ]
    if adapter_name:
        lines.append(f"adapter: {adapter_name}")
    lines.append(f"instruction: !include {instruction_rel}")
    if output_key:
        lines.append(f"output_key: {output_key}")
    if include_contents_none:
        lines.append('include_contents: "none"')
    lines.extend(["disallow_transfer_to_parent: true", "disallow_transfer_to_peers: true", "tools:"])
    for t in tools:
        lines.append(f"  - {t}")
    if skills:
        lines.append("skills:")
        for s in skills:
            lines.append(f"  - {s}")
    lines.append(f"generate_content_config: !include {sampling_rel}")
    return "\n".join(lines) + "\n"


def build_eval_config_yaml(spec: ArmSpec) -> str:
    t_val: int | float = int(spec.max_time_minutes) if float(spec.max_time_minutes).is_integer() else spec.max_time_minutes
    return (
        "evaluation:\n"
        f"  timeout_seconds: {spec.timeout_seconds}\n"
        f"  max_tool_calls: {spec.max_tool_calls}\n"
        f"  max_time_minutes: {t_val}\n"
        f"  max_turns: {spec.max_turns}\n"
    )


def _validate_prompt_safety(
    txt: str,
    label: str,
    allowed_placeholders: frozenset[str] = frozenset(),
) -> None:
    """Reject backslashes and any brace expression outside explicitly allowed ADK placeholders."""
    if chr(92) in txt:
        raise ValueError(f"{label} contains backslash")
    stripped = txt
    for name in allowed_placeholders:
        stripped = stripped.replace("{" + name + "}", "")
    if "{" in stripped or "}" in stripped:
        raise ValueError(f"{label} contains unexpected braces")


def build_system_md(spec: ArmSpec) -> str:
    t_str = str(int(spec.max_time_minutes)) if float(spec.max_time_minutes).is_integer() else str(spec.max_time_minutes)
    if spec.use_public_system_md:
        text = PUBLIC_SYSTEM_MD
        old_pub_budget = "- 28 tool calls and 8 minutes in total."
        new_pub_budget = f"- {spec.max_tool_calls} tool calls and {t_str} minutes in total."
        if old_pub_budget not in text:
            raise ValueError("Budget marker drifted in PUBLIC_SYSTEM_MD")
        text = text.replace(old_pub_budget, new_pub_budget, 1)
        _validate_prompt_safety(text, "prompts/system.md")
        return text

    text = G37_SYSTEM_MD
    old_budget = "You have at most 28 tool calls and 6 minutes."
    new_budget = f"You have at most {spec.max_tool_calls} tool calls and {t_str} minutes."
    if old_budget not in text:
        raise ValueError("Budget marker drifted in G37_SYSTEM_MD")
    text = text.replace(old_budget, new_budget, 1)

    if spec.include_content_scout:
        if _OLD_LOCATE_BLOCK not in text:
            raise ValueError("Locate block drifted in G37_SYSTEM_MD")
        locate_block = _ENHANCED_LOCATE_BLOCK if spec.enhanced_prompts else _CONTENT_SCOUT_LOCATE_BLOCK
        text = text.replace(_OLD_LOCATE_BLOCK, locate_block, 1)

    if spec.enhanced_prompts:
        if _OLD_EDIT_CORE_BLOCK not in text or _OLD_CHECK_BLOCK not in text:
            raise ValueError("Edit/Check marker drifted in G37_SYSTEM_MD")
        text = text.replace(_OLD_EDIT_CORE_BLOCK, _ENHANCED_EDIT_CORE_BLOCK, 1)
        text = text.replace(_OLD_CHECK_BLOCK, _ENHANCED_CHECK_BLOCK, 1)

    _validate_prompt_safety(text, "prompts/system.md")
    return text


def build_analyzer_yaml() -> str:
    return (
        "name: code_analyzer_agent\n"
        "description: Analyzes repository source files and symbol graphs to locate root causes.\n"
        f"model: {BASE_MODEL_ALIAS}\n"
        "instruction: !include ../prompts/analyzer.md\n"
        "tools:\n"
        "  - read_file\n"
        "  - search_similar_code\n"
        "  - get_code_neighbors\n"
        "  - get_code_subgraph\n"
        "generate_content_config: !include ../configs/sampling.yaml\n"
    )


def build_arm_files(spec: ArmSpec) -> dict[str, str]:
    """Build all non-binary configuration, prompt, subagent, and skill files for an arm."""
    files: dict[str, str] = {
        "agent.yaml": build_agent_yaml(spec),
        "configs/sampling.yaml": build_sampling_yaml(spec),
        "eval_config.yaml": build_eval_config_yaml(spec),
    }

    if spec.topology == "d3_critic":
        edit_adapter = spec.adapter_name if spec.use_adapter else None
        locate_adapter = None if spec.scope_adapter_to_edit_only else edit_adapter
        critic_adapter = None if spec.scope_adapter_to_edit_only else edit_adapter

        files["configs/sampling-locate.yaml"] = _sampling_text(
            temperature=0.2,
            max_output_tokens=4096,
            thinking_budget=1024,
            omit_thinking_level=spec.omit_thinking_level,
        )
        files["configs/sampling-edit.yaml"] = _sampling_text(
            temperature=spec.temperature,
            max_output_tokens=spec.max_output_tokens,
            thinking_budget=spec.thinking_budget,
            omit_thinking_level=spec.omit_thinking_level,
        )
        files["configs/sampling-critic.yaml"] = _sampling_text(
            temperature=0.0,
            max_output_tokens=4096,
            thinking_budget=1024,
            omit_thinking_level=spec.omit_thinking_level,
        )
        files["sub_agents/locate.yaml"] = build_stage_subagent_yaml(
            name="locate_agent",
            description="Finds target file, symbol, and verbatim source window via content-scout and AST outline. Never edits.",
            instruction_rel="../prompts/locate.md",
            sampling_rel="../configs/sampling-locate.yaml",
            tools=["run_command", "read_file", "get_status"],
            output_key="locate_report",
            adapter_name=locate_adapter,
            skills=["skills/content-scout"] if spec.include_content_scout else None,
        )
        files["sub_agents/edit.yaml"] = build_stage_subagent_yaml(
            name="edit_agent",
            description="Diagnoses root cause with isolated context, applies minimal verbatim edits, and runs py_compile plus targeted pytest. Does not submit.",
            instruction_rel="../prompts/edit.md",
            sampling_rel="../configs/sampling-edit.yaml",
            tools=["run_command", "read_file", "edit_file", "write_file", "get_status"],
            output_key="edit_report",
            include_contents_none=True,
            adapter_name=edit_adapter,
        )
        files["sub_agents/critic.yaml"] = build_stage_subagent_yaml(
            name="critic_agent",
            description="Fresh-context reviewer that checks git diff and git status, cleans collateral or stray files, and calls submit_patch.",
            instruction_rel="../prompts/critic.md",
            sampling_rel="../configs/sampling-critic.yaml",
            tools=["run_command", "read_file", "edit_file", "get_status", "submit_patch"],
            include_contents_none=True,
            adapter_name=critic_adapter,
        )
        files["prompts/locate.md"] = _LOCATE_MD
        files["prompts/edit.md"] = _EDIT_MD
        files["prompts/critic.md"] = _CRITIC_MD
    else:
        files["prompts/system.md"] = build_system_md(spec)
        if spec.include_code_analyzer:
            files["prompts/analyzer.md"] = LEGACY_ANALYZER_MD
            files["sub_agents/code_analyzer.yaml"] = build_analyzer_yaml()

    if spec.include_content_scout:
        locate_py = get_locate_script_text()
        validate_skill_texts(CONTENT_SCOUT_SKILL_MD, locate_py)
        files["skills/content-scout/SKILL.md"] = CONTENT_SCOUT_SKILL_MD
        files["skills/content-scout/scripts/locate.py"] = locate_py

    return files


def validate_arm_bundle(bundle_dir: Path, spec: ArmSpec) -> dict[str, Any]:
    """Fail closed if wall math, extensions, prompts, or adapter constraints are violated."""
    worst_min = spec.projected_worst_case_minutes()
    if not spec.allow_unsafe_wall and worst_min > GLOBAL_WALL_MINUTES:
        raise ValueError(
            f"Arm {spec.name} worst-case {worst_min:.1f}m exceeds {GLOBAL_WALL_MINUTES:.1f}m 12h wall"
        )

    files = sorted(p for p in bundle_dir.rglob("*") if p.is_file())
    if not files:
        raise ValueError(f"Bundle directory is empty: {bundle_dir}")

    total_bytes = 0
    rel_paths: list[str] = []
    for f in files:
        rel = f.relative_to(bundle_dir).as_posix()
        if "__pycache__" in f.parts or any(part.startswith(".") for part in f.relative_to(bundle_dir).parts):
            raise ValueError(f"Disallowed hidden/cache file in bundle: {rel}")
        if f.suffix.lower() not in ALLOWED_SUBMISSION_EXTENSIONS:
            raise ValueError(f"Disallowed file extension in bundle: {rel}")
        sz = f.stat().st_size
        total_bytes += sz
        rel_paths.append(rel)

    if total_bytes >= MAX_UNPACKED_BYTES:
        raise ValueError(f"Unpacked size {total_bytes} exceeds 3 GiB limit")

    if "agent.yaml" not in rel_paths or "eval_config.yaml" not in rel_paths:
        raise ValueError("Bundle missing agent.yaml or eval_config.yaml at root")

    for prompt_rel in [p for p in rel_paths if p.startswith("prompts/") or p.endswith("SKILL.md")]:
        txt = (bundle_dir / prompt_rel).read_text(encoding="utf-8")
        allowed = ALLOWED_ADK_PLACEHOLDERS if spec.topology == "d3_critic" else frozenset()
        _validate_prompt_safety(txt, prompt_rel, allowed_placeholders=allowed)

    for py_rel in [p for p in rel_paths if p.endswith(".py")]:
        txt = (bundle_dir / py_rel).read_text(encoding="utf-8")
        if chr(92) in txt:
            raise ValueError(f"{py_rel} contains backslash")
        compile(txt, py_rel, "exec")

    if spec.use_adapter:
        cfg = bundle_dir / "adapters" / spec.adapter_name / "adapter_config.json"
        weights = bundle_dir / "adapters" / spec.adapter_name / "adapter_model.safetensors"
        if not cfg.is_file() or not weights.is_file():
            raise ValueError(f"Missing adapter files under adapters/{spec.adapter_name}/")

    manifest_hasher = hashlib.sha256()
    for rel in rel_paths:
        if rel.endswith(".safetensors"):
            manifest_hasher.update(rel.encode("utf-8"))
            manifest_hasher.update(str((bundle_dir / rel).stat().st_size).encode("utf-8"))
        else:
            manifest_hasher.update((bundle_dir / rel).read_bytes())

    return {
        "arm": spec.name,
        "tree_id": manifest_hasher.hexdigest()[:12],
        "file_count": len(rel_paths),
        "files": rel_paths,
        "unpacked_bytes": total_bytes,
        "projected_worst_case_min": round(worst_min, 1),
    }


def materialize_arm_bundle(
    spec: ArmSpec,
    output_dir: Path,
    adapter_source_dir: Path | None = None,
    zip_output_path: Path | None = None,
) -> dict[str, Any]:
    """Write a complete verified arm submission directory and optional zip."""
    worst_min = spec.projected_worst_case_minutes()
    if not spec.allow_unsafe_wall and worst_min > GLOBAL_WALL_MINUTES:
        raise ValueError(
            f"Arm {spec.name} worst-case {worst_min:.1f}m exceeds {GLOBAL_WALL_MINUTES:.1f}m 12h wall"
        )

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for rel, txt in build_arm_files(spec).items():
        dst = output_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(txt, encoding="utf-8", newline="\n")

    if spec.use_adapter:
        if adapter_source_dir is None:
            raise ValueError("adapter_source_dir is required when use_adapter=True")
        dst_adapter = output_dir / "adapters" / spec.adapter_name
        dst_adapter.mkdir(parents=True, exist_ok=True)
        for fn in ("adapter_config.json", "adapter_model.safetensors"):
            src_f = adapter_source_dir / fn
            if not src_f.is_file():
                raise FileNotFoundError(f"Missing adapter artifact: {src_f}")
            shutil.copy2(src_f, dst_adapter / fn)

    summary = validate_arm_bundle(output_dir, spec)
    summary["spec"] = asdict(spec)

    if zip_output_path is not None:
        zip_output_path.parent.mkdir(parents=True, exist_ok=True)
        if zip_output_path.exists():
            zip_output_path.unlink()
        with zipfile.ZipFile(zip_output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for rel in summary["files"]:
                zf.write(output_dir / rel, rel)
        summary["zip_bytes"] = zip_output_path.stat().st_size
        summary["zip_path"] = str(zip_output_path)
        summary["zip_sha256"] = hashlib.sha256(zip_output_path.read_bytes()).hexdigest()

    return summary

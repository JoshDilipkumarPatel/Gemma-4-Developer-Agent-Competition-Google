# Cell 87 - ARM MANIFEST. Run this BEFORE Cell 67B, every time.
#
# Gate G1 subtracts one panel from another. That only means something if the two runs are
# identifiable as different trees, and the current verdict records the skill's sha alone.
# Two runs can share a skill sha and differ in every prompt and tool list, which is exactly
# what P1, P2 and P3 are - so the gate would call them the same arm.
#
# This cell fingerprints the whole agent tree, names the arm, and writes a manifest beside
# the verdicts. Cell 78 records the arm id, and Cell 81 can then say which files moved.
#
# It also answers a question the staging protocol leaves open: what IS the baseline?
import hashlib
import json
import pathlib
import time

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
VERDICT_DIR = pathlib.Path("/kaggle/working/verdicts")

# every file whose content can change behaviour
TRACKED = [
    "agent.yaml",
    "eval_config.yaml",
    "configs/sampling.yaml",
    "prompts/locate.md",
    "prompts/edit.md",
    "prompts/verify.md",
    "sub_agents/locate.yaml",
    "sub_agents/edit.yaml",
    "sub_agents/verify.yaml",
    "skills/repo-scout/SKILL.md",
    "skills/repo-scout/scripts/locate.py",
]

# how to tell from the tree alone whether an intervention is live
SIGNATURES = {
    "skill_repaired": ("skills/repo-scout/scripts/locate.py", "path.name.startswith", None),
    "skill_compiles": ("skills/repo-scout/scripts/locate.py", None, "compiles"),
    "dotfile_filter": ("skills/repo-scout/scripts/locate.py", 'path.name.startswith(".")', None),
    "locate_prompt_synced": ("prompts/locate.md", None, "no_denial"),
    "edit_grants_shell": ("sub_agents/edit.yaml", "run_command", None),
    "edit_prompt_synced": ("prompts/edit.md", "py_compile", None),
    "fix_shapes_present": ("prompts/edit.md", "WHAT THE FIX USUALLY IS", None),
}


def digest(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return "missing"



def _run():
    """The body, so an expected stop is a return and not an IPython banner."""
    print("=" * 78)
    print("ARM MANIFEST")
    print("=" * 78)
    print("  tree:", AGENT_DIR)
    print()

    hashes = {}
    for rel in TRACKED:
        path = AGENT_DIR / rel
        hashes[rel] = digest(path)
        print("  %-38s %s" % (rel, hashes[rel]))

    # a single fingerprint over the whole tree, order-independent by name
    combined = ";".join("%s=%s" % (rel, hashes[rel]) for rel in sorted(hashes))
    tree_id = hashlib.sha256(combined.encode("utf-8")).hexdigest()[:12]
    print()
    print("  TREE ID:", tree_id)

    # --- which interventions are live ---
    print()
    print("  INTERVENTION STATE")
    state = {}
    locate_md = AGENT_DIR / "prompts" / "locate.md"
    edit_md = AGENT_DIR / "prompts" / "edit.md"
    edit_yaml = AGENT_DIR / "sub_agents" / "edit.yaml"
    skill = AGENT_DIR / "skills/repo-scout/scripts/locate.py"

    skill_text = skill.read_text(encoding="utf-8") if skill.is_file() else ""
    state["skill_compiles"] = False
    if skill_text:
        try:
            compile(skill_text, str(skill), "exec")
            state["skill_compiles"] = True
        except SyntaxError:
            pass
    state["dotfile_filter"] = 'path.name.startswith(".")' in skill_text
    state["locate_prompt_synced"] = (
        locate_md.is_file() and "no graph tool" not in locate_md.read_text(encoding="utf-8").lower())
    state["edit_grants_shell"] = (
        edit_yaml.is_file() and "run_command" in edit_yaml.read_text(encoding="utf-8"))
    edit_text = edit_md.read_text(encoding="utf-8") if edit_md.is_file() else ""
    _edit_md_ok = edit_md.is_file()
    _two_tool_denial = "You cannot run commands"
    # Cell 86's signature is that the two-tool denial is GONE. It was briefly reading
    # "py_compile" in edit_text, which is Cell 90's marker - so a tree that removed
    # py_compile correctly, as Cell 93 does, was scored as unsynced and could not be named.
    state["edit_prompt_synced"] = _edit_md_ok and _two_tool_denial not in edit_text
    state["fix_shapes_present"] = "WHAT THE FIX USUALLY IS" in edit_text

    sampling = AGENT_DIR / "configs" / "sampling.yaml"
    sampling_text = sampling.read_text(encoding="utf-8") if sampling.is_file() else ""
    state["thinking_level_removed"] = bool(sampling_text) and (
        "thinking_level" not in sampling_text
    )

    # P4: the py_compile check keys on an exit code and uses -S, so it can terminate
    # Cell 90 rewrites the block to a STANDALONE py_compile keyed on the exit code.
    # Cell 99 chains the same command in front of pytest. A bare substring test cannot
    # tell them apart, and it made every F1 tree read as pycompile_loop_fixed.
    state["pycompile_loop_fixed"] = (
        "python3 -S -m py_compile" in edit_text
        and "&& python3 -m pytest" not in edit_text
    )
    state["edit_reasoning"] = "Answer these three before you edit" in edit_text
    state["edit_verifies"] = "check your work with ONE command" in edit_text
    # The locate stage can be changed by Cell 91. Without this signature the arm name
    # stays the same while the tree changes - the one failure this cell exists to catch.
    state["append_not_replace"] = "ADD TO WHAT IS THERE. DO NOT REPLACE IT" in edit_text
    edit_yaml_path = AGENT_DIR / "sub_agents" / "edit.yaml"
    edit_yaml_text = (
        edit_yaml_path.read_text(encoding="utf-8") if edit_yaml_path.is_file() else ""
    )
    state["edit_context_isolated"] = 'include_contents: "none"' in edit_yaml_text
    locate_yaml_path = AGENT_DIR / "sub_agents" / "locate.yaml"
    locate_yaml_text = (
        locate_yaml_path.read_text(encoding="utf-8")
        if locate_yaml_path.is_file() else ""
    )
    state["graph_tools_declared"] = (
        "get_code_neighbors" in locate_yaml_text
        and "get_code_neighbors" in edit_yaml_text
    )
    state["edit_can_submit"] = "submit_patch" in edit_yaml_text
    state["thoughts_withheld"] = (
        bool(sampling_text) and "include_thoughts: false" in sampling_text
    )
    locate_md = AGENT_DIR / "prompts" / "locate.md"
    locate_md_text = (
        locate_md.read_text(encoding="utf-8") if locate_md.is_file() else ""
    )
    state["outline_recipe"] = "OUTLINE BEFORE YOU PAGE" in locate_md_text
    state["grouped_edits"] = "FEWER, WIDER EDITS" in edit_text
    loop_yaml = AGENT_DIR / "sub_agents" / "fix_loop.yaml"
    loop_text = (
        loop_yaml.read_text(encoding="utf-8") if loop_yaml.is_file() else ""
    )
    chk_yaml = AGENT_DIR / "sub_agents" / "check.yaml"
    chk_text = (
        chk_yaml.read_text(encoding="utf-8") if chk_yaml.is_file() else ""
    )
    verify_md = AGENT_DIR / "prompts" / "verify.md"
    verify_md_text = (
        verify_md.read_text(encoding="utf-8") if verify_md.is_file() else ""
    )
    loc_cfg = AGENT_DIR / "configs" / "locate_sampling.yaml"
    loc_cfg_text = (
        loc_cfg.read_text(encoding="utf-8") if loc_cfg.is_file() else ""
    )
    root_yaml = AGENT_DIR / "agent.yaml"
    root_text = (
        root_yaml.read_text(encoding="utf-8") if root_yaml.is_file() else ""
    )
    sub_dir = AGENT_DIR / "sub_agents"
    n_sub = len(list(sub_dir.glob("*.yaml"))) if sub_dir.is_dir() else 0
    prompt_coder = AGENT_DIR / "prompts" / "coder.md"
    prompt_critic = AGENT_DIR / "prompts" / "critic.md"
    coder_txt = (
        prompt_coder.read_text(encoding="utf-8")
        if prompt_coder.is_file() else ""
    )
    critic_txt = (
        prompt_critic.read_text(encoding="utf-8")
        if prompt_critic.is_file() else ""
    )
    sys_prompt = AGENT_DIR / "prompts" / "system.md"
    sys_txt = (
        sys_prompt.read_text(encoding="utf-8")
        if sys_prompt.is_file() else ""
    )
    state["direct_retrieval"] = (
        "repo-scout/scripts/locate.py" in coder_txt
        or "repo-scout/scripts/locate.py" in sys_txt
        or "repo-scout/scripts/locate.py" in edit_text
    )
    edit_md = AGENT_DIR / "prompts" / "edit.md"
    edit_clean = (
        edit_md.read_text(encoding="utf-8")
        if edit_md.is_file() else ""
    )
    state["edit_prompt_rewritten"] = "## The bar" in edit_clean
    verifier = (
        AGENT_DIR / "skills" / "patch-verifier" / "scripts" / "verify.py"
    )
    state["verifier_skill"] = verifier.is_file()
    state["critic_stage"] = (
        bool(critic_txt) and "git --no-pager diff" in critic_txt
    )
    state["single_agent"] = (
        "name: swe_agent" in root_text and n_sub == 0
    )
    state["locate_thinking_cut"] = (
        "thinking_budget: 512" in loc_cfg_text
        and "thinking_level: low" in loc_cfg_text
)
    state["edit_first"] = "THE EDIT COMES FIRST" in edit_text
    state["scratch_clean"] = (
        "THE REPOSITORY HOLDS THE FIX AND NOTHING ELSE" in edit_text
        and "THE REPOSITORY HOLDS THE FIX AND NOTHING ELSE" in verify_md_text
    )
    state["retry_loop"] = (
        "agent_class: LoopAgent" in loop_text
        and "check_agent" in chk_text
    )
    state["syntax_before_test"] = "py_compile <the file you edited> &&" in edit_text
    state["exit_protocol"] = "HOW TO END THIS STAGE" in edit_text
    state["problem_description_injected"] = (
        edit_text.startswith("The defect you are fixing is described below")
        and "{problem_description}" in edit_text
    )
    state["reproduction_stripped"] = (
        locate_md.is_file()
        and "Do NOT run python3, pytest or any reproduction here" in
        locate_md.read_text(encoding="utf-8")
    )
    state["locate_capped"] = (
        locate_md.is_file()
        and "ALLOCATION. The task has 30 tool calls" in
        locate_md.read_text(encoding="utf-8")
    )

    for name in ("skill_compiles", "dotfile_filter", "locate_prompt_synced",
                 "edit_grants_shell", "edit_prompt_synced", "fix_shapes_present",
                 "thinking_level_removed", "pycompile_loop_fixed",
                 "edit_reasoning", "edit_verifies", "locate_capped",
                 "reproduction_stripped",
                 "problem_description_injected", "exit_protocol",
                 "syntax_before_test", "append_not_replace",
                 "edit_context_isolated", "graph_tools_declared",
                 "edit_can_submit", "thoughts_withheld",
                 "outline_recipe", "grouped_edits", "retry_loop",
                 "scratch_clean", "edit_first", "locate_thinking_cut",
                 "single_agent", "direct_retrieval",
                 "critic_stage", "edit_prompt_rewritten",
                 "verifier_skill"):
        print("    %-22s %s" % (name, "ON " if state[name] else "off"))

    # --- name the arm from what is actually present ---
    # Every arm lists all 11 flags. The matcher takes the FIRST match, so an arm that
    # omits a flag matches a tree that sets it - E1, missing locate_capped, matched a
    # capped tree and reported E1 for a tree that was not E1.
    # Every arm lists all 12 flags. The matcher takes the FIRST match, so an arm that
    # omits a flag matches any tree that sets it.
    # Every arm lists all 12 flags. The matcher takes the FIRST match, so an arm that
    # omits a flag matches any tree that sets it.
    # Every arm lists all 13 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 14 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 15 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 16 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 17 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 19 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 20 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 22 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 22 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 23 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 24 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 25 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 25 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    # Every arm lists all 26 flags. The matcher takes the FIRST match, so an arm
    # that omits a flag matches any tree that sets it.
    expected = {
        # skill repaired
        # G15: THE SINGLE AGENT. One swe_agent, six tools, no sub-agents, and
        # an 8-minute clock instead of 4.5. Every 0.24 public solution is this
        # shape; our three-agent tree put the first edit at call 29 to 32.
        # G16: the hybrid. One agent, deterministic locate.py on call 1, AST zoom,
        # 40 calls, and no file may be created. 4.5 minutes.
        "G16": {"single_agent": True, "direct_retrieval": True},
        # G17: coder cannot submit; a fresh-context critic reads the diff, repairs
        # collateral damage and submits. 4.5 minutes.
        "G17": {"direct_retrieval": True, "critic_stage": True},
        "G15": {"single_agent": True},
        "B0": {
            "skill_compiles": True, "dotfile_filter": False, "locate_prompt_synced": False,
            "edit_grants_shell": False, "edit_prompt_synced": False, "fix_shapes_present": False,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # skill + Cell 86
        "P1": {
            "skill_compiles": True, "dotfile_filter": False, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": False,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P1 + Cell 84
        "P2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": False,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P2 + Cell 80. 5/30.
        "P3": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + Cell 89
        "S1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": True, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + Cell 90
        "P4": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": True, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P4 + Cell 92. 4/10.
        "E1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": True, "edit_reasoning": True,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + 92 + 93
        "V1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": True,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # E1 + Cell 91
        "E2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": True, "edit_reasoning": True,
            "edit_verifies": False, "locate_capped": True, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # E1 + Cell 94
        "R1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": True, "edit_reasoning": True,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + Cell 93
        "V2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # V2 + Cell 94. 5/10.
        "V2R": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + 93 + 94 + 89
        "G1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": True, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": False, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # P3 + Cell 96
        "D1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": False, "locate_capped": False, "reproduction_stripped": False,
            "problem_description_injected": True, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # D1 base + 93 + 94. 5/10.
        "D2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": False, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # D2 + Cell 98. 5/10, 10/10 edited, 0 deaths.
        "D3": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # D3 + 91 + 89
        "X1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": True, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": True, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": False,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # D3 + Cell 99. 5/10.
        "F1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # F1 + 89. 4/10.
        "F2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": True, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # D3 + Cell 100.
        "H1": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": False,
            "append_not_replace": True, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # H1 + Cell 99.
        "H2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": True, "edit_context_isolated": False, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # F1 + Cell 102.
        "G2": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": False,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G2 + Cell 103. rich 5/10 edited 9/10; fastapi 0/10.
        "G3": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # F1 + Cell 103 without 102.
        "G4": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G3 + Cell 104.
        "G5": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": True, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G3 + Cell 105. fastapi 1/10, edited 8, deaths 1.
        # G18: D3 improved, not replaced. locate and edit are the tree that
        # measured 10/10 edited and zero budget deaths; only the third stage
        # changes - a gate becomes a fresh-context critic that reads git diff.
        # G19: G18 plus the prompt rebuilt from the original. edit.md goes from
        # 2,401 characters of accumulated patches to 1,151 with one job, one bar
        # and no contradictions. A tie earns nothing, so this is measured against
        # G18 rather than built on top of it silently.
        # G19: G18 plus the prompt. Cell 121 REPLACES edit.md, so every flag that
        # looked for a marker in the OLD prompt flips off - deliberately. The arm is
        # therefore keyed on the two facts that identify it, not on twenty flags
        # inherited from a prompt that no longer exists.
        # G20: G19 plus the verifier. The edit stage now reads the test that grades
        # the task and RUNS it, receiving the assertion message. In G19 the only
        # check was py_compile, so eight patches submitted blind after reaching the
        # correct file. This is the feedback loop SOTA architectures use.
        "G20": {"critic_stage": True, "verifier_skill": True},
        "G19": {"critic_stage": True, "edit_prompt_rewritten": True},
        # G18: the critic, before the prompt rewrite. Same tree, older edit.md.
        "G18": {"critic_stage": True},
        "G6": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G3 + Cell 106.
        "G7": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": True, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G3 minus submit on edit.
        "G8": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": False,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # LoopAgent x2. rich 5/10, edited 6, deaths 4, 3052 grew 65 pct.
        "G9": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": True,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": True, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G6 + Cell 109 v1. fastapi 0/10 - v1 invited reproduction.
        "G10": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": True,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G6 + Cell 109 v2 + 110. Not yet run.
        "G11": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": True,
            "edit_first": True, "locate_thinking_cut": False
        },
        # G9 + Cell 104. MEASURED 5/10, deaths 4. Retention was not the cost.
        "G12": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": True,
            "edit_can_submit": False, "thoughts_withheld": True, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": True, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": False
        },
        # G6 + Cell 112: locate gets thinking_budget 512 and level low while
        # edit and verify keep 2048. The traces showed 58 s turns in locate;
        # localisation is the one solved stage, so it should be the cheap one.
        "G13": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": True, "graph_tools_declared": True,
            "edit_can_submit": True, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": False, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": True
        },
        # G9 + Cell 112. The retry loop with the headroom Cell 104 could not
        # give it - depth, not retention, is where the clock went.
        "G14": {
            "skill_compiles": True, "dotfile_filter": True, "locate_prompt_synced": True,
            "edit_grants_shell": True, "edit_prompt_synced": True, "fix_shapes_present": True,
            "thinking_level_removed": False, "pycompile_loop_fixed": False, "edit_reasoning": False,
            "edit_verifies": True, "locate_capped": False, "reproduction_stripped": True,
            "problem_description_injected": True, "exit_protocol": True, "syntax_before_test": True,
            "append_not_replace": False, "edit_context_isolated": False, "graph_tools_declared": True,
            "edit_can_submit": False, "thoughts_withheld": False, "outline_recipe": True,
            "grouped_edits": False, "retry_loop": True, "scratch_clean": False,
            "edit_first": False, "locate_thinking_cut": True
        },
    }

    arm = "UNRECOGNISED"
    for name, want in expected.items():
        if all(state[k] == v for k, v in want.items()):
            arm = name
            break

    print()
    print("  ARM:", arm)
    if arm == "UNRECOGNISED":
        print("  This tree matches no planned arm. Either an intervention was applied out of")
        print("  order, or one did not take. Do not run the panel: a run that cannot be named")
        print("  cannot be compared, and Gate G1 has nothing to subtract it from.")
        print("=" * 78)
        return

    # --- write the manifest so the verdict can be attributed ---
    VERDICT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "when": time.strftime("%Y-%m-%d %H:%M:%S"),
        "unix": int(time.time()),
        "arm": arm,
        "tree_id": tree_id,
        "files": hashes,
        "state": state,
    }
    path = VERDICT_DIR / ("arm-%s-%d.json" % (arm, manifest["unix"]))
    path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print()
    print("  manifest:", path)
    print()
    print("=" * 78)
    print("WHAT B0 IS, AND WHY IT IS NOT THE 0.17 TREE")
    print("=" * 78)
    print("  The 0.17 tree shipped a locate.py that raises at import. Keeping it for the")
    print("  baseline would measure a tree we already know is broken, and we would never ship")
    print("  it. So B0 here is the tree with the skill REPAIRED and nothing else - the current")
    print("  best, not the historical score.")
    print()
    print("  That makes B0 the right denominator for P1, P2 and P3, and it means the numbers")
    print("  are not comparable to the leaderboard's 0.17. They are comparable to each other,")
    print("  which is the only thing Gate G1 needs.")
    print("=" * 78)


_run()

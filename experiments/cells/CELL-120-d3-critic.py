# Cell 120 - IMPROVE D3, DO NOT REPLACE IT. Swap the verify stage for a critic.
#
# THE MISTAKE THIS CORRECTS. D3 is the only arm in this project with zero budget deaths
# (5/10 resolved, 10/10 edited). It was measured once, on ten tasks, and then every
# subsequent arm built a new topology instead of improving it. The single-agent rewrite
# scored 5/30 - a tie - and a tie earns nothing. Improving the thing that tied is not
# progress; it is starting over from a different baseline.
#
# So this cell changes exactly one stage of D3:
#
#   D3      locate_agent -> edit_agent -> verify_agent
#                                        ^ runs pytest a second time, then submits
#
#   D3+C    locate_agent -> edit_agent -> critic_agent
#                                        ^ reads git diff, repairs collateral, submits
#
# locate and edit - the two stages D3 measured as working - are not touched. Neither is
# any prompt cell. This is one stage swapped.
#
# WHY A CRITIC AND NOT THE OLD VERIFY. arXiv:2610.34577 (17 designs, 7 models) measured
# four verification layers and found completion gates expensive for their gain, while
# independent review by a critic returned +3.9 to +6.6 pp on SWE-bench at 1.00 to 1.04x
# cost. verify_agent was a gate: it re-ran the same test and submitted.
#
# WHY THE CRITIC READS RATHER THAN WRITES A TEST. arXiv:2609.09133 (ExecCritic) tested
# generating tests with the same model and found it can BACKFIRE: tests from a base agent
# reduced the resolved rate from 61.2 to 57.3 percent, while tests from a much stronger
# model raised it to 65.3. When one model writes both the patch and the test its errors
# agree. A reviewer that reads the diff has no such failure mode, and the second paper
# (arXiv:2609.38812) locates the real weakness elsewhere: agents detect only 61 percent of
# incorrect candidates and repair only half of what they detect. Reading the diff is
# detection. That is the half worth buying.
#
# AND IT ANSWERS THE ONE QUESTION NOTHING IN OUR PIPELINE HAS EVER ASKED. The grader
# validates FAIL_TO_PASS plus PASS_TO_PASS. We have never checked the second half. A patch
# can fix the reported bug and fail the task by breaking a neighbour, and four of our five
# rich targets reach the right file and still fail.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

AGENT_YAML = chr(10).join([
    "name: swe_baseline_agent",
    "agent_class: SequentialAgent",
    "description: Locate, edit, then have a fresh-context critic review the diff.",
    "sub_agents:",
    "  - config_path: sub_agents/locate.yaml",
    "  - config_path: sub_agents/edit.yaml",
    "  - config_path: sub_agents/critic.yaml",
    "",
])

CRITIC_YAML = chr(10).join([
    "name: critic_agent",
    "description: Reviews the diff for collateral damage, repairs it, and submits.",
    "model: " + MODEL,
    "instruction: !include ../prompts/critic.md",
    'include_contents: "none"',
    "disallow_transfer_to_parent: true",
    "disallow_transfer_to_peers: true",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - get_status",
    "  - submit_patch",
    "generate_content_config: !include ../configs/critic_sampling.yaml",
    "",
])

CRITIC_SAMPLING = chr(10).join([
    "temperature: 0.0",
    "top_p: 0.95",
    "top_k: 64",
    "max_output_tokens: 8192",
    "thinking_config:",
    "  thinking_level: medium",
    "  thinking_budget: 2048",
    "  include_thoughts: true",
    "",
])
EVAL_YAML = chr(10).join([
    "evaluation:",
    "  timeout_seconds: 150",
    "  max_tool_calls: 30",
    "  max_time_minutes: 8.0",
    "  max_turns: 60",
    "",
])

LOCATE_ADD = chr(10).join([
    "",
    "## Repository memory - one call, after the candidates come back",
    "",
    "Bugs usually live in recently touched code. After repo-scout returns, check the",
    "history of the top symbol:",
    "",
    "    git log -S \"<symbol_name>\" -n 3 --oneline",
    "",
    "If a recent commit names that symbol, run git show --stat <hash> to confirm the",
    "file. Then continue. If the log is empty or unhelpful, ignore it - it is one",
    "call, not a detour.",
    "",
])
CRITIC_MD = chr(10).join([
    "# Review a patch you did not write",
    "",
    "Another stage has just changed this repository. You have not seen how it decided.",
    "You have the diff, and you have the issue it was asked to fix.",
    "",
    "## The issue",
    "",
    "{problem_description}",
    "",
    "## What to do",
    "",
    "1. Read the change and the tree state:",
    "",
    "       git --no-pager diff HEAD && git status --porcelain",
    "",
    "2. Ask three questions about what you see:",
    "",
    "   a. Does the diff change behaviour the issue describes?",
    "   b. Does it change anything the issue never mentioned - a function signature, a",
    "      default argument, an existing dictionary key, an unrelated method, or a file",
    "      the issue did not name?",
    "   c. Does it remove names or entries that were already there instead of adding to",
    "      them?",
    "",
    "3. If (b) or (c) is yes, undo only that part. You have read_file and edit_file.",
    "   Restore the original text, keep the fix, leave the rest alone. Do not rewrite the",
    "   fix and do not start over - the smallest repair is the best one.",
    "",
    "4. If git status lists a file that is not the fix - a reproduction, a note, a helper",
    "   script - remove it with rm. Whatever is left in the tree is what gets submitted.",
    "",
    "5. If the diff is empty, say so and call submit_patch anyway. An empty task scores",
    "   nothing either way, and stopping cleanly is better than guessing.",
    "",
    "6. Call submit_patch. It does not spend a tool call and it ends the task.",
    "",
    "## How to end",
    "",
    "After submit_patch, reply with one or two sentences - what you repaired, or that the",
    "diff was clean - and stop with no tool call. Do not run the test suite. Do not read",
    "whole files. Do not redo the fix.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("D3 with one stage swapped: verify becomes critic")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    if not root.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    sub = AGENT_DIR / "sub_agents"
    have = sorted(p.name for p in sub.glob("*.yaml")) if sub.is_dir() else []
    print("  sub_agents before:", ", ".join(have) or "(none)")
    root_text = root.read_text(encoding="utf-8")
    critic_is_wired = "critic.yaml" in root_text
    if critic_is_wired and (sub / "critic.yaml").is_file():
        print()
        print("  ALREADY APPLIED - the root already routes through critic.yaml.")
        print("=" * 78)
        return
    if (sub / "critic.yaml").is_file() and not critic_is_wired:
        print("  critic.yaml exists but the ROOT does not reference it.")
        print("  That is the dataset shipping a file the tree never uses. Rewiring.")
    for need in ("locate.yaml", "edit.yaml"):
        if not (sub / need).is_file():
            raise SystemExit("missing sub_agents/%s - run Cell 44e first" % need)
    sampling = AGENT_DIR / "configs" / "sampling.yaml"
    sampling_txt = sampling.read_text(encoding="utf-8") if sampling.is_file() else ""
    checks = {
        "locate is still the first stage": AGENT_YAML.index("locate.yaml") < AGENT_YAML.index("edit.yaml"),
        "critic is the third stage": AGENT_YAML.index("edit.yaml") < AGENT_YAML.index("critic.yaml"),
        "verify is gone from the root": "verify.yaml" not in AGENT_YAML,
        "the critic starts from nothing": 'include_contents: "none"' in CRITIC_YAML,
        "the critic can submit": "submit_patch" in CRITIC_YAML,
        "the critic reads the diff first": "git --no-pager diff HEAD" in CRITIC_MD,
        "the critic repairs rather than rewrites": "smallest repair is the best one" in CRITIC_MD,
        "it handles an empty diff": "If the diff is empty" in CRITIC_MD,
        "the clock is 8 minutes": "max_time_minutes: 8.0" in EVAL_YAML,
        "thinking is medium": "thinking_level: medium" in sampling_txt,
        "one brace pair, the issue": CRITIC_MD.count("{") == 1 and CRITIC_MD.count("}") == 1,
        "the critic is greedy": "temperature: 0.0" in CRITIC_SAMPLING,
        "the critic uses its own config":
            "critic_sampling.yaml" in CRITIC_YAML,
        "locate gains repository memory": "git log -S" in LOCATE_ADD,
        "the clock is 8 min with 60 turns":
            "max_time_minutes: 8.0" in EVAL_YAML and "max_turns: 60" in EVAL_YAML,
        "30 calls": "max_tool_calls: 30" in EVAL_YAML,
    }
    for k, ok in checks.items():
        print("  %-44s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return
    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    root.write_text(AGENT_YAML, encoding="utf-8")
    (sub / "critic.yaml").write_text(CRITIC_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "critic.md").write_text(CRITIC_MD, encoding="utf-8")
    (AGENT_DIR / "configs" / "critic_sampling.yaml").write_text(
        CRITIC_SAMPLING, encoding="utf-8"
    )
    locate_md = AGENT_DIR / "prompts" / "locate.md"
    if locate_md.is_file() and "Repository memory" not in locate_md.read_text(encoding="utf-8"):
        previous = locate_md.read_text(encoding="utf-8")
        locate_md.write_text(previous + LOCATE_ADD, encoding="utf-8")
        print("  locate.md gained the git log step")
    (AGENT_DIR / "eval_config.yaml").write_text(EVAL_YAML, encoding="utf-8")
    removed = []
    for name in ("verify.yaml",):
        p = sub / name
        if p.is_file():
            p.unlink()
            removed.append(name)
    print()
    print("  written: agent.yaml, sub_agents/critic.yaml, prompts/critic.md")
    print("  removed:", ", ".join(removed) or "nothing")
    print("RESULT: locate and edit are D3's; the third stage is now a reviewer.")
    print("=" * 78)


_run()

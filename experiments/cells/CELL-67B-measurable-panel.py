# Cell 67B - THE PANEL. Same runner as Cell 67, with a 45-minute screen mode.
#
# Cell 67 is untouched; its active cohort is one canary task.
#
# MODE = "SCREEN"  10 tasks, ~45 min   five resolved in P1, five did not
# MODE = "FULL"    30 tasks, ~2h15m   stratified by repository
# SMOKE = True     1 task,  ~2 min     a wiring canary, not a measurement
#
# A 30-task panel is too expensive to pay per hypothesis when three are left. The screen
# exists so a change can be rejected cheaply: no movement -> do not promote. Two or more
# -> run FULL.
#
# WHY THE COHORT IS 30 AND NOT 9, measured against the updated dataset:
#
#   129 public tasks
#    -4  resolve on an empty patch (requests_7309, 7315, 7427, rich_3468)
#   -22  reference a test package absent from the shipped 124-wheel house
#   =103 collectable and non-trivial
#
# FASTAPI IS EXCLUDED FROM THE SCREEN. Three of six fastapi tasks returned exit 2
# panel despite producing correct patches (993, 805, 490 chars) - the harness could not
# collect. Six tasks that cannot resolve are six tasks of information lost. They stay in
# FULL for comparability.

import asyncio
import concurrent.futures
import json
from pathlib import Path

import yaml
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps._configs import EventsCompactionConfig
from swegemma.config import EvalConfig, build_submission_limits
from swegemma.evaluate import Evaluator
from swegemma.models import load_tasks
from swegemma.results import append_task_result

assert "models" in dir(), "Server state is gone: re-run Cell 46 before this cell."
AGENT_DIR = Path("/kaggle/working/submission")

# TASK_IDS = ["fastapi_14349", "fastapi_14356", "fastapi_14361", "fastapi_14430", "fastapi_14458", "fastapi_14479", "fastapi_14873", "fastapi_15023", "fastapi_15588", "fastapi_9425", "requests_7205", "requests_7328", "requests_7427", "requests_7502", "rich_2725", "rich_3470", "rich_3521", "rich_3782", "rich_3882", "rich_4079"]# rich_3882 first = canary
SMOKE = False

# MODE CONTROLS THE COST. A 30-task panel is 2h15m and that is too much to pay per
# hypothesis when three are left. A 10-task screen is 45 minutes and catches movement.
#
#   "SCREEN"  10 tasks: five resolved in P1 (regression) and five did not (gain)
#             did not (they detect gains). 45 minutes.
#   "FULL"    30 tasks, stratified by repository. 2h15m.
#
# THE SCREEN RULE: no movement -> do not promote. Two or more -> run FULL.
# A screen that gains 1 and loses 1 has told you the change is noise.
MODE = "SCREEN"

SCREEN_TASKS = [
    # five that resolved in P1 - a regression shows up here immediately
    "rich_2725", "rich_3882", "rich_2943", "rich_3006", "rich_3043",
    # five that did not - a gain shows up here
    "rich_3470", "requests_7205", "requests_6592", "requests_7433", "rich_3052",
]

FULL_TASKS = [
    # the historical nine - kept so earlier panels stay comparable
    "rich_2725", "rich_3470", "rich_3521", "rich_3782", "rich_3882", "rich_4079",
    "requests_7205", "requests_7328", "requests_7502",
    # rich, stratified
    "rich_2943", "rich_3006", "rich_3043", "rich_3052",
    "rich_3061", "rich_3063", "rich_3064",
    # requests, stratified
    "requests_6589", "requests_6592", "requests_6629", "requests_6644", "requests_6757",
    "requests_7433", "requests_7505",
    # fastapi, each verified against its snapshot with BOTH screens. Excluded from
    # SCREEN: three of these six returned exit 2 in P1 despite correct patches.
    "fastapi_11194", "fastapi_11355", "fastapi_13207", "fastapi_13537",
    "fastapi_14077", "fastapi_14099",
    # the only httpx task
    "httpx_3672",
]

if SMOKE:
    TASK_IDS = ["rich_3882"]
elif MODE == "SCREEN":
    TASK_IDS = list(SCREEN_TASKS)
elif MODE == "FULL":
    TASK_IDS = list(FULL_TASKS)
else:
    raise SystemExit('MODE must be "SCREEN", "FULL" or "SMOKE"')

EFFECTIVE = "SMOKE" if SMOKE else MODE
print("panel: %d task(s), MODE=%s" % (len(TASK_IDS), EFFECTIVE))
print("  about %.0f minutes at 4.5 min/task" % (len(TASK_IDS) * 4.5))
if SMOKE:
    print("  a canary, not a measurement: one task cannot clear the gate")
elif MODE == "SCREEN":
    print("  screen rule: no movement -> do not promote; 2+ -> run FULL")
WORKING = Path("/kaggle/working")
BUDGET_LOG = WORKING / "ab_budget.json"

# Record the tree the panel is about to run under, BEFORE the first task. Cell 78 reads
# this instead of hashing the current disk state. Without it, re-running Cell 78 after a
# later edit re-stamps an old panel with the new tree, and the gate compares two runs that
# were actually the same panel - or two different trees believing they are the same.
import hashlib as _hashlib

TREE_FILES = (
    "agent.yaml", "eval_config.yaml", "configs/sampling.yaml",
    "prompts/locate.md", "prompts/edit.md", "prompts/verify.md",
    "sub_agents/locate.yaml", "sub_agents/edit.yaml", "sub_agents/verify.yaml",
    "skills/repo-scout/SKILL.md", "skills/repo-scout/scripts/locate.py",
)
_tree = {}
for _rel in TREE_FILES:
    _path = AGENT_DIR / _rel
    _tree[_rel] = (
        _hashlib.sha256(_path.read_bytes()).hexdigest()[:12] if _path.is_file() else "missing"
    )
TREE_ID = _hashlib.sha256(
    ";".join("%s=%s" % (k, _tree[k]) for k in TREE_FILES).encode("utf-8")
).hexdigest()[:12]

# the six intervention signatures, so the manifest names the arm without Cell 87
_skill = (AGENT_DIR / "skills/repo-scout/scripts/locate.py")
_skill_text = _skill.read_text(encoding="utf-8") if _skill.is_file() else ""
_locate_md = (AGENT_DIR / "prompts/locate.md").read_text(encoding="utf-8")
_edit_md = (AGENT_DIR / "prompts/edit.md").read_text(encoding="utf-8")
_edit_yaml = (AGENT_DIR / "sub_agents/edit.yaml").read_text(encoding="utf-8")
_sigs = {
    "skill_compiles": _skill.is_file(),
    "dotfile_filter": 'path.name.startswith(".")' in _skill_text,
    "locate_prompt_synced": "There is no graph tool here" not in _locate_md,
    "edit_grants_shell": "run_command" in _edit_yaml,
    "edit_prompt_synced": "You cannot run commands" not in _edit_md,
    "fix_shapes_present": "WHAT THE FIX USUALLY IS" in _edit_md,
}
_arm = "B0" if _sigs["skill_compiles"] else "BROKEN"
if _sigs["skill_compiles"] and _sigs["locate_prompt_synced"] and _sigs["edit_grants_shell"]:
    _arm = "P1"
    if _sigs["dotfile_filter"]:
        _arm = "P2"
        if _sigs["fix_shapes_present"]:
            _arm = "P3"

print("tree id: %s   arm: %s" % (TREE_ID, _arm))
print("  " + "  ".join("%s=%s" % (k, "ON" if v else "off") for k, v in _sigs.items()))

VERDICT = {
    0: "RESOLVED",
    1: "test failed (agent)",
    2: "collection error (missing deps - not the agent)",
    -1: "budget death (agent, no patch)",
}


def run_sync(coro_or_fn, *args, **kwargs):
    fn = (lambda: coro_or_fn(*args, **kwargs)) if callable(coro_or_fn) else (lambda: coro_or_fn)
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(lambda: asyncio.run(fn())).result()
    return asyncio.run(fn())


budget = json.loads(BUDGET_LOG.read_text(encoding="utf-8")) if BUDGET_LOG.is_file() else {}
print("budget in force:", budget or "unlogged")

DATA_DIR = Path("/kaggle/input/competitions/gemma-4-developer-agent")
TASKS = load_tasks(DATA_DIR / "tasks.jsonl")
ev = yaml.safe_load((AGENT_DIR / "eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]
limits, gen_constraints = build_submission_limits()

rows = []
for index, task_id in enumerate(TASK_IDS, start=1):
    task = next((t for t in TASKS if t.instance_id == task_id), None)
    if task is None:
        print(f"[{index}/{len(TASK_IDS)}] {task_id}: not in the public task list, skipped")
        continue
    results_dir = WORKING / f"results_{task_id}"
    eval_config = EvalConfig(
        tasks_path=DATA_DIR / "tasks.jsonl",
        snapshots_dir=DATA_DIR / "snapshots",
        results_dir=results_dir,
        submission_dir=AGENT_DIR,
        models=models,
        sandbox="subprocess",
        timeout_seconds=int(ev["timeout_seconds"]),
        max_time_minutes=float(ev["max_time_minutes"]),
        max_tool_calls=int(ev["max_tool_calls"]),
        max_turns=int(ev["max_turns"]),
        limits=limits,
        generation_constraints=gen_constraints,
        adapter_manifest=adapters,
        context_cache_config=ContextCacheConfig(min_tokens=2048, ttl_seconds=1800, cache_intervals=10),
        events_compaction_config=EventsCompactionConfig(
            compaction_interval=15,
            overlap_size=2,
            token_threshold=14336,
            event_retention_size=5,
        ),
        graph_dir=str(DATA_DIR / "graphs"),
        embeddings_dir=str(DATA_DIR / "embeddings"),
        wheels_dir=DATA_DIR / "wheels",
        verbose=False,
    )
    result = run_sync(Evaluator(eval_config).evaluate_task, task=task, task_index=index, total_tasks=len(TASK_IDS))
    append_task_result(result, results_dir)
    patch = result.agent_patch or ""
    code = result.test_exit_code
    files = [line.split("diff --git a/")[-1] for line in patch.splitlines() if line.startswith("diff --git ")]
    rows.append(
        {
            "task": task_id,
            "exit": code,
            "resolved": bool(result.resolved),
            "patch_chars": len(patch),
            "tool_calls": result.tool_calls,
            "duration_s": round(result.duration_seconds, 1),
            "files": files,
        }
    )
    print(
        f"[{index}/{len(TASK_IDS)}] instance={task_id} exit={code} [{VERDICT.get(code, '?')}] "
        f"resolved={result.resolved} patch_chars={len(patch)} tool_calls={result.tool_calls} "
        f"duration={result.duration_seconds:.1f}s files={files}"
    )

print()
print("| task | exit | resolved | patch_chars | tool_calls | duration_s |")
print("|---|---|---|---|---|---|")
for row in rows:
    print(
        f"| {row['task']} | {row['exit']} | {row['resolved']} | {row['patch_chars']} | "
        f"{row['tool_calls']} | {row['duration_s']} |"
    )
resolved = sum(1 for row in rows if row["resolved"])
print(f"resolved {resolved}/{len(rows)}   budget {budget.get('pick', '?')} "
      f"({ev['max_time_minutes']} min / {ev['max_tool_calls']} calls)")
(WORKING / "panel_last.json").write_text(
    json.dumps({"budget": budget, "tree_id": TREE_ID, "arm": _arm,
                "tree": _tree, "rows": rows}, indent=2),
    encoding="utf-8")
print("saved", WORKING / "panel_last.json")
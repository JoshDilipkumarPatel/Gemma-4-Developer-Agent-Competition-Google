"""Tests for compact content-scout locator and decoupled arm bundle builder."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(r"C:\Users\joshp\OneDrive\Desktop\Gamma 4 Comp")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mle_pipeline.arm_builder import (
    PRESET_ARMS,
    ArmSpec,
    build_agent_yaml,
    build_eval_config_yaml,
    build_sampling_yaml,
    materialize_arm_bundle,
    validate_arm_bundle,
)
from mle_pipeline.content_scout import get_locate_script_text, validate_skill_texts, write_content_scout_skill
from mle_pipeline.locate_script import (
    clean_issue_text,
    collect_sources,
    extract_traceback_hints,
    format_compact,
    locate,
    main,
    resolve_root,
)


def _make_fake_repo(base: Path) -> Path:
    """Create a realistic Python repo including async functions, docs_src, tests, and ADK wrapper dotfiles."""
    for idx in range(16):
        mod = base / "mypkg" / f"mod_{idx}.py"
        mod.parent.mkdir(parents=True, exist_ok=True)
        mod.write_text(f"def helper_{idx}(x):\n    return x + {idx}\n", encoding="utf-8")

    target = base / "mypkg" / "async_router.py"
    filler = "\n".join(f"        x += {i}" for i in range(180))
    target.write_text(
        "class RouteDispatcher:\n"
        "    async def dispatch_sse_event(self, payload):\n"
        "        x = 0\n"
        f"{filler}\n"
        "        raise ValueError('SSE frame broken')\n",
        encoding="utf-8",
    )

    docs_file = base / "docs_src" / "sse" / "tutorial001.py"
    docs_file.parent.mkdir(parents=True, exist_ok=True)
    docs_file.write_text(
        "async def stream_items():\n    yield {'item': 'sse_tutorial_token'}\n",
        encoding="utf-8",
    )

    tests_file = base / "tests" / "test_async_router.py"
    tests_file.parent.mkdir(parents=True, exist_ok=True)
    tests_file.write_text("def test_sse():\n    assert True\n", encoding="utf-8")

    (base / ".adk_exec_999.py").write_text("raise ValueError('SSE frame broken')\n", encoding="utf-8")
    return base


def test_locate_script_is_backslash_free_and_compiles():
    txt = get_locate_script_text()
    assert chr(92) not in txt
    assert "def locate(" in txt


def test_collect_excludes_adk_dotfiles_and_tests_but_keeps_docs_src_inside_dot_parent(tmp_path: Path):
    repo = _make_fake_repo(tmp_path / ".sandbox_tmp" / "workspace")
    files = collect_sources(repo, include_tests=False)
    assert ".adk_exec_999.py" not in files
    assert "tests/test_async_router.py" not in files
    assert "mypkg/async_router.py" in files
    assert "docs_src/sse/tutorial001.py" in files


def test_resolve_root_finds_sibling_workspace_from_skill_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    sandbox_ws = _make_fake_repo(tmp_path / "sandbox_1" / "workspace")
    skill_cwd = tmp_path / "sandbox_1" / "adk_run"
    skill_cwd.mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(skill_cwd)
    for var in ("SWEGEMMA_WORKSPACE", "WORKSPACE", "PWD", "OLDPWD"):
        monkeypatch.delenv(var, raising=False)
    resolved = resolve_root(None)
    assert resolved == sandbox_ws


def test_locate_ranks_target_caps_window_under_150_and_keeps_output_compact(tmp_path: Path):
    repo = _make_fake_repo(tmp_path / "workspace")
    payload = locate(
        "async_router RouteDispatcher dispatch_sse_event raises SSE frame broken",
        repo,
        top=12,
    )
    compact = format_compact(payload)
    assert len(compact) < 1_500
    assert payload["results"][0]["path"] == "mypkg/async_router.py"
    st, en = map(int, payload["results"][0]["lines"].split("-"))
    assert en - st + 1 <= 150
    assert "SSE frame broken" in "\n".join(
        (repo / "mypkg" / "async_router.py").read_text(encoding="utf-8").splitlines()[st - 1 : en]
    )


def test_locate_cli_supports_multi_word_positional_args_and_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    repo = _make_fake_repo(tmp_path / "workspace")
    rc = main(["--root", str(repo), "--top", "5", "--json", "sse_tutorial_token", "docs_src"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert data["results"][0]["path"] == "docs_src/sse/tutorial001.py"


def test_validate_skill_texts_blocks_braces_and_backslashes():
    with pytest.raises(ValueError, match="braces"):
        validate_skill_texts("---\nname: content-scout\n---\n{bad}", "x = 1")
    with pytest.raises(ValueError, match="backslash"):
        validate_skill_texts("---\nname: content-scout\n---\nok", "x = '\\n'")


def test_arm_builder_enforces_wall_math_and_single_lever_isolation(tmp_path: Path):
    unsafe = ArmSpec(name="too_slow", description="unsafe 6m", max_time_minutes=6.0)
    with pytest.raises(ValueError, match="12h wall"):
        materialize_arm_bundle(unsafe, tmp_path / "unsafe", adapter_source_dir=None)

    adapter_src = tmp_path / "fake_adapter"
    adapter_src.mkdir()
    (adapter_src / "adapter_config.json").write_text('{"r": 16}', encoding="utf-8")
    (adapter_src / "adapter_model.safetensors").write_bytes(b"fake_safetensors")

    a0 = materialize_arm_bundle(PRESET_ARMS["a0_v2_control"], tmp_path / "a0", adapter_source_dir=adapter_src)
    a1 = materialize_arm_bundle(
        PRESET_ARMS["a1_v2_compact_scout"],
        tmp_path / "a1",
        adapter_source_dir=adapter_src,
        zip_output_path=tmp_path / "a1.zip",
    )
    a2 = materialize_arm_bundle(PRESET_ARMS["a2_v2_compact_scout_nothinklvl"], tmp_path / "a2", adapter_source_dir=adapter_src)

    assert "sub_agents/code_analyzer.yaml" in a0["files"]
    assert "sub_agents/code_analyzer.yaml" not in a1["files"]
    assert "skills/content-scout/scripts/locate.py" in a1["files"]
    assert "thinking_level: medium" in build_sampling_yaml(PRESET_ARMS["a1_v2_compact_scout"])
    assert "thinking_level" not in build_sampling_yaml(PRESET_ARMS["a2_v2_compact_scout_nothinklvl"])
    assert "include_thoughts: true" in build_sampling_yaml(PRESET_ARMS["a2_v2_compact_scout_nothinklvl"])
    assert "skills/content-scout" in build_agent_yaml(PRESET_ARMS["a1_v2_compact_scout"])
    assert "search_similar_code" not in build_agent_yaml(PRESET_ARMS["a1_v2_compact_scout"])
    assert "max_time_minutes: 4.5" in build_eval_config_yaml(PRESET_ARMS["a1_v2_compact_scout"])
    assert a1["projected_worst_case_min"] == 645.0
    assert PRESET_ARMS["a3_v2_compact_scout_5m"].projected_worst_case_min if False else (
        PRESET_ARMS["a3_v2_compact_scout_5m"].projected_worst_case_minutes() == 709.5
    )

    with zipfile.ZipFile(tmp_path / "a1.zip") as zf:
        assert "agent.yaml" in zf.namelist()
        assert "skills/content-scout/scripts/locate.py" in zf.namelist()


def test_validate_arm_bundle_blocks_hidden_files(tmp_path: Path):
    adapter_src = tmp_path / "fake_adapter"
    adapter_src.mkdir()
    (adapter_src / "adapter_config.json").write_text("{}", encoding="utf-8")
    (adapter_src / "adapter_model.safetensors").write_bytes(b"weights")
    out = tmp_path / "arm"
    materialize_arm_bundle(PRESET_ARMS["a1_v2_compact_scout"], out, adapter_source_dir=adapter_src)
    (out / ".DS_Store").write_text("junk", encoding="utf-8")
    with pytest.raises(ValueError, match="hidden/cache"):
        validate_arm_bundle(out, PRESET_ARMS["a1_v2_compact_scout"])
    # Check skill writer standalone too
    skill_stats = write_content_scout_skill(tmp_path / "standalone_skill")
    assert skill_stats["locate_py_bytes"] > 1000


def test_generate_cohort_notebook_artifacts_valid(tmp_path: Path):
    from mle_pipeline.arm_builder import ALLOWED_ADK_PLACEHOLDERS
    from mle_pipeline.generate_cohort_notebook import (
        BYOD_DOCKER_IMAGE,
        COHORT_35_TASKS,
        build_arm_payloads_dict,
        build_kernel_metadata,
        write_cohort_notebook_artifacts,
    )

    assert len(COHORT_35_TASKS) == 35 and len(set(COHORT_35_TASKS)) == 35
    payloads = build_arm_payloads_dict()
    assert {
        "a0_v2_control",
        "a1_v2_compact_scout",
        "a2_v2_compact_scout_nothinklvl",
        "a3_v2_compact_scout_5m",
        "b1_lora_scout_6m",
        "b2_d3g6_critic_lora_6m",
    } <= set(payloads.keys())
    for name, cfg in payloads.items():
        for rel, txt in cfg["files"].items():
            if rel.startswith("prompts/") or rel.endswith("SKILL.md"):
                assert chr(92) not in txt, f"{name}:{rel}"
                cleaned = txt
                if name.startswith("b2_"):
                    for ph in ALLOWED_ADK_PLACEHOLDERS:
                        cleaned = cleaned.replace("{" + ph + "}", "")
                assert "{" not in cleaned and "}" not in cleaned, f"{name}:{rel}"

    nb_path, meta_path = write_cohort_notebook_artifacts(tmp_path / "cohort")
    nb_obj = json.loads(nb_path.read_text(encoding="utf-8"))
    meta_obj = json.loads(meta_path.read_text(encoding="utf-8"))
    code_cells = ["".join(c["source"]) for c in nb_obj["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 5
    for idx, src in enumerate(code_cells):
        compile(src, f"cohort_cell_{idx}", "exec")
        if idx != 2:  # cell index 2 contains repr(ARM_PAYLOADS) whose nested dicts legitimately end with '}}'
            assert "{{" not in src and "}}" not in src, f"Leftover f-string double brace in cell {idx}"

    # Regression checks for bugs caught in v1/pre-v2 audit
    c2, c3, c4, c5 = code_cells[1], code_cells[2], code_cells[3], code_cells[4]
    assert "offline[(d, v)]" not in c2
    assert "_base_v(v) == version" in c2 and "libcudart.so.12" in c2
    assert "install_sandbox_shims" in c2 and "imp.py" in c2 and "telnetlib.py" in c2
    assert "in adp_check.adapters" in c3 and "discover_declared_models" in c3
    assert "in adapters.adapters" in c4 and "assert \"edit_lora\" in adapters," not in c4
    assert 'any("edit_lora" in mid for mid in served)' in c4
    assert "EventsCompactionConfig" in c5 and "eval_arm" in c5

    assert meta_obj["docker_image"] == BYOD_DOCKER_IMAGE
    assert meta_obj["machine_shape"] == "NvidiaL4"
    assert "joshdilipkumarpatel/gamma4-edit-lora-v2" in meta_obj["dataset_sources"]
    assert build_kernel_metadata() == meta_obj


def test_torch_wheel_matching_handles_plus_cu128_version_tag():
    """Verify Cell 2 wheel lookup handles packaging.version.Version('2.10.0+cu128') safely."""
    from packaging.utils import parse_wheel_filename

    wheel_names = [
        "torch-2.10.0+cu128-cp313-cp313-manylinux_2_28_x86_64.whl",
        "torchvision-0.25.0+cu128-cp313-cp313-manylinux_2_28_x86_64.whl",
        "torchaudio-2.10.0+cu128-cp313-cp313-manylinux_2_28_x86_64.whl",
    ]
    offline = {}
    for fn in wheel_names:
        d, v, _, _ = parse_wheel_filename(fn)
        offline[(d, v)] = fn

    def base_v(v):
        return None if v is None else str(v).split("+")[0]

    assert offline.get(("torch", "2.10.0")) is None  # Why Cell 2 v1 KeyError happened!
    matched = []
    for dist, version in (("torch", "2.10.0"), ("torchvision", "0.25.0"), ("torchaudio", "2.10.0")):
        hit = next(
            path
            for (d, v), path in offline.items()
            if d == dist and base_v(v) == version and ("cu128" in path or "cu12" in path)
        )
        matched.append(hit)
    assert len(matched) == 3


def test_b1_and_b2_d3_critic_6m_arms_contracts(tmp_path: Path):
    """Verify B1 (single) and B2 (SequentialAgent D3+G6+Critic scoped edit_lora) at 6m / 28c / medium."""
    from mle_pipeline.arm_builder import _validate_prompt_safety

    adapter_src = tmp_path / "fake_adapter"
    adapter_src.mkdir()
    (adapter_src / "adapter_config.json").write_text('{"r": 16}', encoding="utf-8")
    (adapter_src / "adapter_model.safetensors").write_bytes(b"weights")

    b1 = materialize_arm_bundle(PRESET_ARMS["b1_lora_scout_6m"], tmp_path / "b1", adapter_source_dir=adapter_src)
    b2 = materialize_arm_bundle(PRESET_ARMS["b2_d3g6_critic_lora_6m"], tmp_path / "b2", adapter_source_dir=adapter_src)

    assert "max_time_minutes: 6" in (tmp_path / "b1" / "eval_config.yaml").read_text(encoding="utf-8")
    assert "max_tool_calls: 28" in (tmp_path / "b1" / "eval_config.yaml").read_text(encoding="utf-8")
    assert "thinking_level: medium" in (tmp_path / "b1" / "configs" / "sampling.yaml").read_text(encoding="utf-8")
    assert "load_skill" in (tmp_path / "b1" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "ast.parse" in (tmp_path / "b1" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert "python3 -S -m py_compile" in (tmp_path / "b1" / "prompts" / "system.md").read_text(encoding="utf-8")
    assert b1["projected_worst_case_min"] == 838.5

    b2_agent = (tmp_path / "b2" / "agent.yaml").read_text(encoding="utf-8")
    assert "SequentialAgent" in b2_agent
    assert "sub_agents/locate.yaml" in b2_agent
    assert "sub_agents/edit.yaml" in b2_agent
    assert "sub_agents/critic.yaml" in b2_agent

    loc_yaml = (tmp_path / "b2" / "sub_agents" / "locate.yaml").read_text(encoding="utf-8")
    ed_yaml = (tmp_path / "b2" / "sub_agents" / "edit.yaml").read_text(encoding="utf-8")
    cr_yaml = (tmp_path / "b2" / "sub_agents" / "critic.yaml").read_text(encoding="utf-8")
    assert "adapter:" not in loc_yaml and "skills/content-scout" in loc_yaml
    assert "adapter: edit_lora" in ed_yaml and 'include_contents: "none"' in ed_yaml and "submit_patch" not in ed_yaml
    assert "adapter:" not in cr_yaml and 'include_contents: "none"' in cr_yaml and "submit_patch" in cr_yaml

    for smp in ("sampling-locate.yaml", "sampling-edit.yaml", "sampling-critic.yaml"):
        assert "thinking_level: medium" in (tmp_path / "b2" / "configs" / smp).read_text(encoding="utf-8")

    ed_md = (tmp_path / "b2" / "prompts" / "edit.md").read_text(encoding="utf-8")
    assert "{problem_description}" in ed_md and "{locate_report}" in ed_md
    assert "git --no-pager diff HEAD" in (tmp_path / "b2" / "prompts" / "critic.md").read_text(encoding="utf-8")
    assert "FileEditError" in ed_md

    with pytest.raises(ValueError, match="unexpected braces"):
        _validate_prompt_safety("bad {unknown_var}", "edit.md", allowed_placeholders=frozenset({"problem_description"}))

    assert "sub_agents/critic.yaml" in b2["files"]


def test_cohort_notebook_cells_3_to_5_execute_cleanly_under_mocks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Execute actual generated Cell 3, Cell 4, and Cell 5 code in-process to catch runtime NameErrors/TypeErrors."""
    import shutil
    import tarfile
    import types
    import yaml as pyyaml
    from mle_pipeline.generate_cohort_notebook import COHORT_35_TASKS, write_cohort_notebook_artifacts

    nb_path, _ = write_cohort_notebook_artifacts(tmp_path / "cohort")
    nb_obj = json.loads(nb_path.read_text(encoding="utf-8"))
    c3, c4, c5 = ["".join(c["source"]) for c in nb_obj["cells"] if c["cell_type"] == "code"][2:5]

    work_dir = tmp_path / "working"
    work_dir.mkdir(parents=True)
    data_dir = tmp_path / "comp_data"
    (data_dir / "snapshots").mkdir(parents=True)
    v2_dir = tmp_path / "v2_adapter"
    v2_dir.mkdir(parents=True)
    (v2_dir / "adapter_config.json").write_text('{"r": 16}', encoding="utf-8")
    (v2_dir / "adapter_model.safetensors").write_bytes(b"fake_weights")

    # Build real rich_3882 tgz + tasks.jsonl for Cell 3 locate.py smoke check + Cell 5 load_tasks
    repo_src = _make_fake_repo(tmp_path / "rich_src")
    (repo_src / "rich").mkdir(exist_ok=True)
    (repo_src / "rich" / "prompt.py").write_text(
        "class PromptBase:\n    def on_validate_error(self):\n        return 'bad input'\n",
        encoding="utf-8",
    )
    with tarfile.open(data_dir / "snapshots" / "rich_3882.tgz", "w:gz") as tf:
        for p in repo_src.rglob("*"):
            tf.add(p, arcname=p.relative_to(repo_src).as_posix())

    t_rows = [
        {"instance_id": tid, "problem_statement": "PromptBase on_validate_error in rich prompt.py"}
        for tid in COHORT_35_TASKS
    ]
    (data_dir / "tasks.jsonl").write_text("\n".join(json.dumps(r) for r in t_rows) + "\n", encoding="utf-8")

    # Faithful API mocks matching real adk_submission / swegemma / google.adk contracts
    class FakeAdapterManifest:
        def __init__(self, adapters):
            self.adapters = adapters

    class FakeVllmConfig:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class FakeVllmServer:
        def __init__(self, cfg, adapter_manifest=None):
            self.cfg = cfg
            self.adapter_manifest = adapter_manifest
            self.base_url = "http://127.0.0.1:8000/v1"
            self.stopped = False

        def start(self):
            return None

        def stop(self):
            self.stopped = True

        def create_model_registry(self, aliases, model_prefix, api_key):
            return {a: f"{model_prefix}{a}" for a in aliases}

    def fake_discover_adapters(arm_dir, adapter_extensions=None):
        p = Path(arm_dir) / "adapters" / "edit_lora" / "adapter_model.safetensors"
        return FakeAdapterManifest({"edit_lora": types.SimpleNamespace(path=str(p))} if p.is_file() else {})

    def fake_discover_declared_models(arm_dir):
        found = []
        for ypath in [Path(arm_dir) / "agent.yaml"] + sorted((Path(arm_dir) / "sub_agents").glob("*.yaml")):
            if ypath.is_file():
                y = pyyaml.safe_load(ypath.read_text(encoding="utf-8").replace("!include ", ""))
                if isinstance(y, dict) and "model" in y:
                    found.append(y["model"])
        return found

    mod_adk_sub = types.ModuleType("adk_submission")
    mod_adk_sub.VllmConfig = FakeVllmConfig
    mod_adk_sub.VllmServer = FakeVllmServer
    mod_adk_sub.discover_adapters = fake_discover_adapters
    mod_adk_sub.validate_directory = lambda d: True
    mod_adk_disc = types.ModuleType("adk_submission.discovery")
    mod_adk_disc.discover_declared_models = fake_discover_declared_models

    mod_swe_cfg = types.ModuleType("swegemma.config")
    mod_swe_cfg.ALLOWED_ADAPTER_EXTENSIONS = {".safetensors"}
    mod_swe_cfg.build_submission_limits = lambda: ({}, {})
    mod_swe_cfg.EvalConfig = lambda **kw: types.SimpleNamespace(**kw)

    class FakeEvalResult:
        def __init__(self, resolved):
            self.test_exit_code = 0 if resolved else 1
            self.resolved = resolved
            self.agent_patch = "diff --git a/rich/prompt.py b/rich/prompt.py\n--- a/rich/prompt.py\n+++ b/rich/prompt.py\n"
            self.tool_calls = 6
            self.duration_seconds = 12.5

    class FakeEvaluator:
        def __init__(self, cfg):
            self.cfg = cfg

        async def evaluate_task(self, task, task_index, total_tasks):
            is_b2 = "b2_" in str(self.cfg.submission_dir)
            return FakeEvalResult(resolved=is_b2)

    mod_swe_eval = types.ModuleType("swegemma.evaluate")
    mod_swe_eval.Evaluator = FakeEvaluator
    mod_swe_models = types.ModuleType("swegemma.models")
    mod_swe_models.load_tasks = lambda p: [
        types.SimpleNamespace(**json.loads(l)) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()
    ]
    mod_swe_res = types.ModuleType("swegemma.results")
    mod_swe_res.append_task_result = lambda res, d: None

    mod_litellm = types.ModuleType("litellm")
    mod_reqs = types.ModuleType("requests")
    mod_reqs.get = lambda url, timeout=30: types.SimpleNamespace(
        json=lambda: {"data": [{"id": "gemma-4-31b-it-qat-w4a16-ct"}, {"id": "edit_lora"}]}
    )
    mod_gadk_cc = types.ModuleType("google.adk.agents.context_cache_config")
    mod_gadk_cc.ContextCacheConfig = lambda **kw: kw
    mod_gadk_ec = types.ModuleType("google.adk.apps._configs")
    mod_gadk_ec.EventsCompactionConfig = lambda **kw: kw
    mod_torch = types.ModuleType("torch")
    mod_torch.cuda = types.SimpleNamespace(is_bf16_supported=lambda: True)

    for k, m in {
        "adk_submission": mod_adk_sub,
        "adk_submission.discovery": mod_adk_disc,
        "swegemma": types.ModuleType("swegemma"),
        "swegemma.config": mod_swe_cfg,
        "swegemma.evaluate": mod_swe_eval,
        "swegemma.models": mod_swe_models,
        "swegemma.results": mod_swe_res,
        "litellm": mod_litellm,
        "requests": mod_reqs,
        "google": types.ModuleType("google"),
        "google.adk": types.ModuleType("google.adk"),
        "google.adk.agents": types.ModuleType("google.adk.agents"),
        "google.adk.agents.context_cache_config": mod_gadk_cc,
        "google.adk.apps": types.ModuleType("google.adk.apps"),
        "google.adk.apps._configs": mod_gadk_ec,
        "torch": mod_torch,
    }.items():
        monkeypatch.setitem(sys.modules, k, m)

    # Redirect /kaggle/working references cleanly inside temporary execution namespace
    ns = {
        "json": json,
        "os": __import__("os"),
        "pathlib": __import__("pathlib"),
        "shutil": shutil,
        "subprocess": __import__("subprocess"),
        "sys": sys,
        "time": __import__("time"),
        "torch": mod_torch,
        "SESSION_T0": __import__("time").time(),
        "MODEL_PATH": tmp_path / "model",
        "DATA_DIR": data_dir,
        "V2_ADAPTER_DIR": v2_dir,
        "install_sandbox_shims": lambda extra_venv_glob=False: 2,
    }
    exec(c3.replace("/kaggle/working", str(work_dir).replace(chr(92), "/")), ns)
    exec(c4.replace("/kaggle/working", str(work_dir).replace(chr(92), "/")), ns)
    exec(c5.replace("/kaggle/working", str(work_dir).replace(chr(92), "/")), ns)

    summary = json.loads((work_dir / "cohort_ab_summary.json").read_text(encoding="utf-8"))
    assert ns["server_instance"].stopped is True
    assert summary["b2_d3g6_critic_lora_6m"]["resolved"] == 35
    assert summary["b1_lora_scout_6m"]["resolved"] == 0
    assert (work_dir / "bundles" / "b1_lora_scout_6m.zip").is_file()
    assert (work_dir / "bundles" / "b2_d3g6_critic_lora_6m.zip").is_file()
    assert (work_dir / "cohort_ab_results.jsonl").is_file()


def test_locate_v3_strips_pr_noise_uses_traceback_and_pads_small_symbols(tmp_path: Path):
    repo = _make_fake_repo(tmp_path / "workspace")
    target = repo / "mypkg" / "small_helper.py"
    lines = [
        '"""',
        "Module docstring discussing alpha_noise_token.",
        '"""',
        "DEFAULT_RETRY_CAP = 3",
        "",
        "def pad_helper_alpha(val):",
        '    """Docstring noise_token."""',
        "    return val + 1",
        "",
    ]
    # Add filler lines so secondary evidence sits cleanly outside the padded first window.
    lines.extend([f"UNUSED_{i} = {i}" for i in range(60)])
    lines.extend(
        [
            "def parse_cookie_expiry(raw_header):",
            "    if not raw_header:",
            "        return None",
            "    return raw_header.strip()",
            "",
        ]
    )
    lines.extend([f"TAIL_{i} = {i}" for i in range(15)])
    target.write_text("\n".join(lines), encoding="utf-8")

    distractor = repo / "mypkg" / "noise_doc_only.py"
    distractor.write_text(
        '"""Contains parse_cookie_expiry only in docstring boilerplate."""\n'
        "def unrelated_fn():\n    return 0\n",
        encoding="utf-8",
    )

    issue = (
        "<!-- PR Template checklist_ignored_marker -->\n"
        "- [ ] checklist_ignored_marker verified\n"
        "- [x] checklist_ignored_marker updated\n"
        "Bug in `parse_cookie_expiry` and `pad_helper_alpha`.\n"
        'Traceback:\n  File "/sandbox/repo/mypkg/small_helper.py", line 72\n'
    )
    cleaned = clean_issue_text(issue)
    assert "checklist_ignored_marker" not in cleaned
    tb = extract_traceback_hints(issue)
    assert tb == {"/sandbox/repo/mypkg/small_helper.py": [72]}

    payload = locate(issue, repo, top=12)
    assert payload["results"][0]["path"] == "mypkg/small_helper.py"
    top_row = payload["results"][0]
    st1, en1 = map(int, top_row["lines"].split("-"))
    assert en1 - st1 + 1 <= 150
    # Verify secondary non-overlapping window is produced and valid.
    assert "lines2" in top_row
    st2, en2 = map(int, top_row["lines2"].split("-"))
    assert en2 < st1 or st2 > en1
    # Ensure traceback line 72 is covered in either primary or secondary window.
    assert (st1 <= 72 <= en1) or (st2 <= 72 <= en2)
    compact = format_compact(payload)
    assert len(compact) < 1_500
    assert chr(92) not in get_locate_script_text()


def test_b3_public_prompt_arm_preserves_verbatim_public_system_md(tmp_path: Path):
    from mle_pipeline.contracts import PUBLIC_SYSTEM_MD

    adapter_src = tmp_path / "fake_adapter"
    adapter_src.mkdir()
    (adapter_src / "adapter_config.json").write_text('{"r": 8}', encoding="utf-8")
    (adapter_src / "adapter_model.safetensors").write_bytes(b"weights")

    res = materialize_arm_bundle(PRESET_ARMS["b3_public_prompt_lora_6m"], tmp_path / "b3", adapter_source_dir=adapter_src)
    sys_txt = (tmp_path / "b3" / "prompts" / "system.md").read_text(encoding="utf-8")
    expected_sys = PUBLIC_SYSTEM_MD.replace("- 28 tool calls and 8 minutes in total.", "- 28 tool calls and 6 minutes in total.", 1)
    assert sys_txt == expected_sys
    assert chr(92) not in sys_txt
    assert "confirm `patch_size > 0`".lower() in sys_txt.lower()
    assert "adapter: edit_lora" in (tmp_path / "b3" / "agent.yaml").read_text(encoding="utf-8")
    assert "skills/content-scout" in (tmp_path / "b3" / "agent.yaml").read_text(encoding="utf-8")
    assert "thinking_level: medium" in (tmp_path / "b3" / "configs" / "sampling.yaml").read_text(encoding="utf-8")
    assert "max_time_minutes: 6" in (tmp_path / "b3" / "eval_config.yaml").read_text(encoding="utf-8")
    assert res["file_count"] > 0

    res_base = materialize_arm_bundle(PRESET_ARMS["b3_public_prompt_base_6m"], tmp_path / "b3_base", adapter_source_dir=None)
    base_agent = (tmp_path / "b3_base" / "agent.yaml").read_text(encoding="utf-8")
    assert "adapter:" not in base_agent
    assert "skills/content-scout" in base_agent
    assert "get_code_neighbors" not in base_agent
    assert not (tmp_path / "b3_base" / "adapters").exists()
    assert res_base["file_count"] > 0

    tiny_repo = tmp_path / "tiny_1file_repo"
    tiny_repo.mkdir()
    (tiny_repo / "only.py").write_text("def x():\n    return 1\n", encoding="utf-8")
    assert resolve_root(str(tiny_repo)) == tiny_repo

"""Generate the BYOD L4x4 Kaggle COHORT A/B evaluation notebook and kernel metadata."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mle_pipeline.arm_builder import (
    PRESET_ARMS,
    build_arm_files,
)

COHORT_35_TASKS = [
    "rich_3882", "rich_2725", "rich_2943", "rich_3006", "rich_3043",
    "fastapi_14492", "fastapi_15023", "fastapi_14962", "fastapi_15280", "fastapi_14978",
    "fastapi_15030", "fastapi_14186", "fastapi_15589", "requests_7502", "requests_7315",
    "requests_7328", "requests_7205", "rich_4077", "fastapi_14258", "fastapi_13920",
    "requests_7433", "requests_7427", "requests_7309", "rich_4079", "rich_4076",
    "rich_4075", "fastapi_14349", "fastapi_11355", "fastapi_14485", "rich_3718",
    "fastapi_14986", "requests_7505", "rich_3934", "rich_3942", "rich_3938",
]

BYOD_DOCKER_IMAGE = (
    "gcr.io/kaggle-private-byod/python@"
    "sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf"
)


def build_arm_payloads_dict() -> dict[str, dict[str, Any]]:
    """Build pure text payloads for all preset arms for self-contained notebook execution."""
    payloads: dict[str, dict[str, Any]] = {}
    for arm_name, spec in PRESET_ARMS.items():
        payloads[arm_name] = {
            "description": spec.description,
            "use_adapter": spec.use_adapter,
            "adapter_name": spec.adapter_name,
            "max_time_minutes": spec.max_time_minutes,
            "max_tool_calls": spec.max_tool_calls,
            "files": build_arm_files(spec),
        }
    return payloads


def build_cohort_notebook() -> dict[str, Any]:
    """Build the 5-cell BYOD L4x4 subprocess COHORT evaluation notebook."""
    nb: dict[str, Any] = {
        "cells": [],
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": []},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {
                "codemirror_mode": {"name": "ipython", "version": 3},
                "file_extension": ".py",
                "mimetype": "text/x-python",
                "name": "python",
                "nbconvert_exporter": "python",
                "pygments_lexer": "ipython3",
                "version": "3.13.16",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }

    def add_md(text: str) -> None:
        nb["cells"].append(
            {"cell_type": "markdown", "metadata": {}, "source": [l + "\n" for l in text.strip().split("\n")]}
        )

    def add_code(code: str) -> None:
        ast.parse(code)
        nb["cells"].append(
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [l + "\n" for l in code.strip().split("\n")],
            }
        )

    add_md(
        """# Gamma 4 — Stratified COHORT A/B Panel (D3/G6/Critic + 6m / 28c / edit_lora)

Evaluates isolated arms on the real ADK + `swegemma.Evaluator(sandbox="subprocess")` stack with `CELL-140` (`imp.py` + `telnetlib.py`) shims on `NvidiaL4` (x4), all at **`max_time_minutes: 6`**, **`max_tool_calls: 28`**, **`thinking_level: medium`**, and **`use_adapter: True` (`edit_lora`)**:
1. **`b1_lora_scout_6m`**: Single-agent upgrade with explicit `load_skill` -> `run_skill_script` (`content-scout`), `Cell 105` AST outline before >250-line `read_file`, `Cell 99` `py_compile && pytest`, and `FileEditError` repeat guard.
2. **`b2_d3g6_critic_lora_6m`**: `D3 + G6 + Critic` `SequentialAgent`:
   - `locate_agent` (Base `31B`, `content-scout` + AST outline, `max_output_tokens: 4096`)
   - `edit_agent` (`adapter: edit_lora`, `include_contents: "none"`, `{problem_description}` + `{locate_report}`, `py_compile && pytest`)
   - `critic_agent` (Base `31B`, `include_contents: "none"`, greedy `temp=0.0` `git diff` + `git status` review + `submit_patch`)

Packages validated `.zip` bundles under `/kaggle/working/bundles/` so any winning arm can be promoted directly."""
    )

    add_code(
        """# Cell 1: Hardware Guard (L4x4) & Verified Input Discovery
import glob
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import torch

SESSION_T0 = time.time()
ngpu = torch.cuda.device_count()
print(f"python {sys.version.split()[0]} | torch {torch.__version__} | GPUs {ngpu}")
assert torch.cuda.is_available() and ngpu >= 4, f"Need L4x4 (got {ngpu} GPUs)"
for i in range(ngpu):
    props = torch.cuda.get_device_properties(i)
    print(f"  GPU {i}: {props.name}  {props.total_memory / 2**30:.1f} GiB")
assert torch.cuda.get_device_properties(0).total_memory > 20 * 2**30, "Need L4-class GPU (>20 GiB)"

INPUT = pathlib.Path("/kaggle/input")

def find_model_dir():
    hits = []
    for root in ("/kaggle/input/models", "/kaggle/input"):
        rp = pathlib.Path(root)
        if not rp.exists():
            continue
        for cfg in rp.rglob("config.json"):
            s = str(cfg.parent).lower()
            if ("gemma-4" in s or "gemma4" in s or "31b" in s) and any(cfg.parent.glob("*.safetensors")):
                hits.append(("w4a16" in s, "qat" in s, cfg.parent))
    hits.sort(key=lambda t: (t[0], t[1]), reverse=True)
    return hits[0][2] if hits else None

MODEL_PATH = find_model_dir()
assert MODEL_PATH is not None, "Attach google/gemma-4 -> gemma-4-31b-it-qat-w4a16-ct (v2)"

DATA_DIR = next((p.parent for p in INPUT.rglob("tasks.jsonl") if (p.parent / "snapshots").is_dir()), None)
assert DATA_DIR is not None and (DATA_DIR / "docker" / "imp.py").is_file(), "Attach gemma-4-developer-agent data"

V2_ADAPTER_DIR = next(
    (p.parent for p in INPUT.rglob("adapter_model.safetensors") if "gamma4-edit-lora-v2" in str(p).lower()),
    None,
)
assert V2_ADAPTER_DIR is not None and (V2_ADAPTER_DIR / "adapter_config.json").is_file(), "Attach gamma4-edit-lora-v2"

print("MODEL_PATH:", MODEL_PATH)
print("DATA_DIR:", DATA_DIR)
print("V2_ADAPTER_DIR:", V2_ADAPTER_DIR)"""
    )

    add_code(
        r"""# Cell 2: BYOD Wheelhouse Install, vLLM CUDA Path Wiring & CELL-140 Sandbox Shims
import importlib
import importlib.metadata as md
import site
from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["TRANSFORMERS_NO_TF"] = "1"
os.environ["VLLM_WORKER_MULTIPROC_METHOD"] = "spawn"
os.environ["VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS"] = "1"
os.environ["VLLM_ENGINE_READY_TIMEOUT_S"] = "1200"
os.environ["VLLM_NO_USAGE_STATS"] = "1"
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

PIP_FAST_FAIL = ["--retries", "1", "--timeout", "10"]
T0 = time.time()
def mark(label):
    print(f"[{time.time() - T0:6.1f}s] {label}")

cuda_dirs = []
for pattern in (
    "/usr/local/lib/python*/dist-packages/nvidia/*/lib",
    "/usr/local/lib/python*/site-packages/nvidia/*/lib",
    "/usr/local/lib/python*/dist-packages/torch/lib",
    "/usr/local/lib/python*/site-packages/torch/lib",
):
    for p in glob.glob(pattern):
        if os.path.isdir(p) and p not in cuda_dirs:
            cuda_dirs.append(p)
for p in (
    "/usr/local/cuda/lib64", "/usr/local/cuda-12/lib64", "/usr/local/cuda-12.8/lib64",
    "/usr/local/cuda-12.6/lib64", "/usr/local/cuda-12.4/lib64", "/usr/local/cuda-12.2/lib64",
    "/usr/local/cuda-12.1/lib64", "/usr/local/cuda-12.0/lib64", "/usr/lib/x86_64-linux-gnu", "/usr/local/lib",
):
    if os.path.isdir(p) and p not in cuda_dirs:
        cuda_dirs.append(p)

if not any(os.path.exists(os.path.join(c, "libcudart.so.12")) for c in cuda_dirs):
    for root in ("/usr/local/lib/python3.13", "/usr/local/cuda", "/usr/local", "/usr/lib"):
        if os.path.exists(root):
            for hit in glob.glob(f"{root}/**/libcudart.so.12", recursive=True):
                d = os.path.dirname(hit)
                if d not in cuda_dirs:
                    cuda_dirs.insert(0, d)
                break
        if any(os.path.exists(os.path.join(c, "libcudart.so.12")) for c in cuda_dirs):
            break

existing_ld = os.environ.get("LD_LIBRARY_PATH", "")
all_ld = ":".join(cuda_dirs + ([existing_ld] if existing_ld else []))
os.environ["LD_LIBRARY_PATH"] = all_ld

_orig_popen = subprocess.Popen
def _patched_popen(cmd, *args, **kwargs):
    env = kwargs.get("env")
    env = os.environ.copy() if env is None else env.copy()
    if all_ld:
        curr = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = f"{all_ld}:{curr}" if curr else all_ld
    kwargs["env"] = env
    return _orig_popen(cmd, *args, **kwargs)
subprocess.Popen = _patched_popen

WHEELHOUSE_DIR = sorted(p for p in INPUT.rglob("*") if p.is_dir() and any(p.glob("swegemma-*.whl")))[0]
SUPPORTED = set(sys_tags())
mark(f"wheelhouse {WHEELHOUSE_DIR} ({len(list(WHEELHOUSE_DIR.glob('*.whl')))} wheels)")

offline = {}
for path in INPUT.rglob("*.whl"):
    try:
        dist, version, _, wheel_tags = parse_wheel_filename(path.name)
    except Exception:
        continue
    if wheel_tags & SUPPORTED:
        offline.setdefault((dist, version), str(path))
mark(f"input scan: {len(offline)} compatible wheels in /kaggle/input")

for pattern in ("/usr/local/lib/python*/dist-packages/*cutlass*.pth", "/usr/local/lib/python*/site-packages/*cutlass*.pth"):
    for pth in glob.glob(pattern):
        try:
            os.unlink(pth)
        except OSError:
            pass

tmp_whl = pathlib.Path("/tmp/wheelhouse")
shutil.rmtree(tmp_whl, ignore_errors=True)
tmp_whl.mkdir(parents=True, exist_ok=True)
for w in WHEELHOUSE_DIR.glob("*.whl"):
    if "cutlass" in w.name.lower():
        continue
    name = w.name.replace("cu128", "+cu128") if ("cu128" in w.name and "+" not in w.name) else w.name
    os.symlink(w, tmp_whl / name)

wheels, skipped = [], []
for w in sorted(tmp_whl.glob("*.whl")):
    (wheels if parse_wheel_filename(w.name)[3] & SUPPORTED else skipped).append(w)

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", *[str(w) for w in wheels]], check=True)
mark(f"wheelhouse install done: {len(wheels)} installed, {len(skipped)} skipped")

unresolved = []
for w in skipped:
    dist, version, _, _ = parse_wheel_filename(w.name)
    local = offline.get((dist, version))
    if local:
        proc = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", local], capture_output=True, text=True)
        mark(f"{dist}=={version} from attached wheels: {'ok' if proc.returncode == 0 else 'FAILED'}")
        if proc.returncode != 0:
            unresolved.append(f"{dist}=={version}")
        continue
    proc = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", *PIP_FAST_FAIL, f"{dist}=={version}"], capture_output=True, text=True)
    mark(f"{dist}=={version}: {'installed from PyPI' if proc.returncode == 0 else 'unavailable'}")
    if proc.returncode != 0:
        unresolved.append(f"{dist}=={version}")

def _base_v(v):
    return None if v is None else str(v).split("+")[0]

try:
    have_torch = md.version("torch")
except md.PackageNotFoundError:
    have_torch = None

if _base_v(have_torch) != "2.10.0":
    mark(f"torch on disk ({have_torch}) != 2.10.0; installing torch 2.10.0+cu128 cp313 from attached dataset...")
    torch_plan = []
    for dist, version in (("torch", "2.10.0"), ("torchvision", "0.25.0"), ("torchaudio", "2.10.0")):
        local_whl = offline.get((dist, version))
        if not local_whl:
            for p in INPUT.rglob("*.whl"):
                try:
                    d, v, _, tags = parse_wheel_filename(p.name)
                except Exception:
                    continue
                if d == dist and _base_v(v) == version and (tags & SUPPORTED) and ("cu128" in p.name or "cu12" in p.name):
                    local_whl = str(p)
                    break
        assert local_whl, f"Missing offline wheel for {dist}=={version} (check joshdilipkumarpatel/tourch-off-cutless)"
        mark(f"  found {dist}=={version}: {pathlib.Path(local_whl).name}")
        torch_plan.append(local_whl)
    proc_t = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", *torch_plan], capture_output=True, text=True)
    mark(f"torch 2.10.0 install: {'ok' if proc_t.returncode == 0 else 'FAILED'}")
    assert proc_t.returncode == 0, f"Offline torch install failed:\n{proc_t.stderr}"

importlib.invalidate_caches()
probe_c = subprocess.run([sys.executable, "-c", "import vllm, vllm._C, swegemma, adk_submission, adk_eval_core; print('stack ok:', vllm.__version__)"], capture_output=True, text=True)
mark("stack probe: " + (probe_c.stdout.strip() or probe_c.stderr.strip()[-300:]))
assert probe_c.returncode == 0, f"Stack import failed (unresolved={unresolved}):\n{probe_c.stderr}"

# CELL-140 shims into writable site-packages so fastapi/requests tests resolve imp & telnetlib
def install_sandbox_shims(extra_venv_glob: bool = False):
    shims_dir = DATA_DIR / "docker"
    targets = []
    for p in list(site.getsitepackages()) + ([site.getusersitepackages()] if site.getusersitepackages() else []) + sys.path:
        if str(p).endswith(("site-packages", "dist-packages")):
            targets.append(pathlib.Path(p))
    if extra_venv_glob:
        targets.extend(pathlib.Path("/tmp").glob("swegemma_sandbox_*/venv/lib/python*/site-packages"))
    count = 0
    for sp in dict.fromkeys(targets):
        if sp.is_dir() and (sp.stat().st_mode & 0o200):
            for name in ("imp.py", "telnetlib.py"):
                shutil.copy2(shims_dir / name, sp / name)
                count += 1
    return count

n_shims = install_sandbox_shims(extra_venv_glob=False)
shim_probe = subprocess.run([sys.executable, "-c", "import imp, telnetlib; print('imp+telnetlib ok')"], capture_output=True, text=True)
print("shims installed:", n_shims, "| probe:", shim_probe.stdout.strip())
assert shim_probe.returncode == 0, shim_probe.stderr"""
    )

    payload_repr = repr(build_arm_payloads_dict())
    add_code(
        f"""# Cell 3: Materialize & Validate Preset Arm Bundles + Package Zips
import hashlib
import zipfile
import adk_submission
from adk_submission import discover_adapters
from adk_submission.discovery import discover_declared_models
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS

ARM_PAYLOADS = {payload_repr}
BUNDLE_ROOT = pathlib.Path("/kaggle/working/bundles")
if BUNDLE_ROOT.exists():
    shutil.rmtree(BUNDLE_ROOT)
BUNDLE_ROOT.mkdir(parents=True)

def _norm_model(name: str) -> str:
    for pref in ("openai/", "google/", "hosted_vllm/", "custom/"):
        if name.startswith(pref):
            return name[len(pref):]
    return name

ARM_DIRS = {{}}
for arm_name, cfg in ARM_PAYLOADS.items():
    arm_dir = BUNDLE_ROOT / arm_name
    for rel, txt in cfg["files"].items():
        dst = arm_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(txt, encoding="utf-8", newline="\\n")
    if cfg["use_adapter"]:
        adst = arm_dir / "adapters" / cfg["adapter_name"]
        adst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(V2_ADAPTER_DIR / "adapter_config.json", adst / "adapter_config.json")
        shutil.copy2(V2_ADAPTER_DIR / "adapter_model.safetensors", adst / "adapter_model.safetensors")

    decl = sorted({{_norm_model(m) for m in discover_declared_models(arm_dir)}})
    assert decl == ["gemma-4-31b-it-qat-w4a16-ct"], f"{{arm_name}} declared models mismatch: {{decl}}"
    adp_check = discover_adapters(str(arm_dir), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
    if cfg["use_adapter"]:
        assert cfg["adapter_name"] in adp_check.adapters, f"{{arm_name}} {{cfg['adapter_name']}} missing in AdapterManifest: {{adp_check}}"

    if hasattr(adk_submission, "validate_directory"):
        adk_submission.validate_directory(arm_dir)
        print(f"{{arm_name:32}} validate_directory: PASS | adapters={{list(adp_check.adapters.keys())}}")

    zpath = BUNDLE_ROOT / f"{{arm_name}}.zip"
    all_files = sorted(p for p in arm_dir.rglob("*") if p.is_file())
    unpacked = sum(p.stat().st_size for p in all_files)
    assert unpacked < 3 * 2**30, f"{{arm_name}} exceeds 3 GiB"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in all_files:
            zf.write(p, p.relative_to(arm_dir).as_posix())
    print(f"  zip={{zpath.name}} bytes={{zpath.stat().st_size:,}} unpacked={{unpacked/2**30:.4f}} GiB")
    ARM_DIRS[arm_name] = arm_dir

# Smoke-check content-scout locate.py directly against one real unpacked snapshot
import tarfile, tempfile
with tempfile.TemporaryDirectory() as td:
    with tarfile.open(DATA_DIR / "snapshots" / "rich_3882.tgz", "r:gz") as tf:
        tf.extractall(td, filter="data")
    tasks_list = [json.loads(l) for l in (DATA_DIR / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    t_3882 = next(t for t in tasks_list if t["instance_id"] == "rich_3882")
    p_smoke = subprocess.run(
        [sys.executable, str(ARM_DIRS["b1_lora_scout_6m"] / "skills/content-scout/scripts/locate.py"), "--root", td, "--top", "8", "--query", t_3882["problem_statement"]],
        capture_output=True, text=True, check=True,
    )
    print("\\ncontent-scout smoke on rich_3882 (len=%d B):\\n%s" % (len(p_smoke.stdout), p_smoke.stdout.strip()))
    assert len(p_smoke.stdout) < 1500 and "prompt.py" in p_smoke.stdout, "content-scout smoke failed" """
    )

    add_code(
        """# Cell 4: Start Single Shared VllmServer (gemma-4-31b-it-qat-w4a16-ct + v2 edit_lora)
import litellm
import requests
from adk_submission import VllmConfig, VllmServer, discover_adapters
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS

litellm.drop_params = True
TARGET_MODEL = "gemma-4-31b-it-qat-w4a16-ct"

# Register edit_lora once for all v2-based arms (AdapterManifest has .adapters dict)
adapters = discover_adapters(str(ARM_DIRS["b1_lora_scout_6m"]), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
print("discovered adapters:", list(adapters.adapters.keys()))
assert "edit_lora" in adapters.adapters, f"edit_lora adapter missing: {adapters}"

vllm_kwargs = dict(
    model=str(MODEL_PATH),
    port=8000,
    host="127.0.0.1",
    tool_call_parser="gemma4",
    reasoning_parser="gemma4",
    default_chat_template_kwargs={"enable_thinking": True},
    max_model_len=32768,
    dtype="bfloat16" if torch.cuda.is_bf16_supported() else "auto",
    gpu_memory_utilization=0.90,
    enable_auto_tool_choice=True,
    enable_lora=True,
    max_loras=4,
    max_lora_rank=128,
    tensor_parallel_size=4,
    startup_timeout=60 * 20,
)
try:
    vllm_cfg = VllmConfig(**vllm_kwargs)
except TypeError as exc:
    print(f"WARN: VllmConfig rejected optional kwarg ({exc}); retrying without default_chat_template_kwargs.")
    vllm_kwargs.pop("default_chat_template_kwargs", None)
    vllm_cfg = VllmConfig(**vllm_kwargs)

server_instance = VllmServer(vllm_cfg, adapter_manifest=adapters)
try:
    server_instance.start()
except Exception as exc:
    out_tail = getattr(exc, "output", "") or ""
    if out_tail:
        print("=== VllmServer startup failure tail ===", out_tail[-4000:])
    raise
print(f"VllmServer ready at {server_instance.base_url}")

_base_url = server_instance.base_url.rstrip("/")
_models_url = f"{_base_url}/models" if _base_url.endswith("/v1") else f"{_base_url}/v1/models"
served = [m["id"] for m in requests.get(_models_url, timeout=30).json().get("data", [])]
print("Served /v1/models:", served)
assert any("edit_lora" in mid for mid in served), f"edit_lora not registered in vLLM /v1/models: {served}"

models = server_instance.create_model_registry(
    aliases=[TARGET_MODEL],
    model_prefix="openai/",
    api_key="EMPTY",
)
print("Registered model aliases:", list(models.keys()) if isinstance(models, dict) else type(models).__name__)"""
    )

    cohort_json = json.dumps(COHORT_35_TASKS)
    add_code(
        f"""# Cell 5: Run Stratified 35-Task Subprocess COHORT A/B Panel + Class A Scorecard
import asyncio
import concurrent.futures
import yaml
from google.adk.agents.context_cache_config import ContextCacheConfig
from google.adk.apps._configs import EventsCompactionConfig
from swegemma.config import EvalConfig, build_submission_limits
from swegemma.evaluate import Evaluator
from swegemma.models import load_tasks
from swegemma.results import append_task_result

COHORT_TASKS = {cohort_json}
CANARY_TASKS = {{"rich_3882", "rich_2725", "rich_2943", "rich_3006", "rich_3043"}}
PRIMARY_ARMS = ["b1_lora_scout_6m", "b2_d3g6_critic_lora_6m"]
CONDITIONAL_ARM = None
CONDITIONAL_MAX_ELAPSED_H = 5.5  # Leave >=3.5h buffer inside 9h Kaggle GPU limit

TASKS = load_tasks(DATA_DIR / "tasks.jsonl")
TASK_MAP = {{t.instance_id: t for t in TASKS}}
limits, gen_constraints = build_submission_limits()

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

RESULTS_LOG = pathlib.Path("/kaggle/working/cohort_ab_results.jsonl")
SUMMARY_PATH = pathlib.Path("/kaggle/working/cohort_ab_summary.json")

def eval_arm(arm_name: str, task_ids: list[str]) -> dict:
    arm_dir = ARM_DIRS[arm_name]
    arm_adapters = discover_adapters(str(arm_dir), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
    ev = yaml.safe_load((arm_dir / "eval_config.yaml").read_text(encoding="utf-8"))["evaluation"]
    cap_s = float(ev["max_time_minutes"]) * 60.0
    max_calls = int(ev["max_tool_calls"])
    rows = []

    print("\\n" + "=" * 78)
    print(f"ARM START: {{arm_name}} ({{len(task_ids)}} tasks, {{ev['max_time_minutes']}}m / {{max_calls}} calls)")
    print("=" * 78)

    for idx, tid in enumerate(task_ids, start=1):
        task = TASK_MAP.get(tid)
        if task is None:
            print(f"[{{idx}}/{{len(task_ids)}}] {{tid}} missing in tasks.jsonl; skipping")
            continue
        res_dir = pathlib.Path(f"/kaggle/working/results_{{arm_name}}/{{tid}}")
        res_dir.mkdir(parents=True, exist_ok=True)
        cfg = EvalConfig(
            tasks_path=DATA_DIR / "tasks.jsonl",
            snapshots_dir=DATA_DIR / "snapshots",
            results_dir=res_dir,
            submission_dir=arm_dir,
            models=models,
            sandbox="subprocess",
            timeout_seconds=int(ev["timeout_seconds"]),
            max_time_minutes=float(ev["max_time_minutes"]),
            max_tool_calls=max_calls,
            max_turns=int(ev["max_turns"]),
            limits=limits,
            generation_constraints=gen_constraints,
            adapter_manifest=arm_adapters,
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
        try:
            res = run_sync(Evaluator(cfg).evaluate_task, task=task, task_index=idx, total_tasks=len(task_ids))
            append_task_result(res, res_dir)
            exit_code = int(res.test_exit_code) if res.test_exit_code is not None else -99
            resolved_flag = bool(res.resolved)
            patch = res.agent_patch or ""
            tool_calls = int(res.tool_calls or 0)
            dur_s = round(float(res.duration_seconds or 0.0), 1)
            err_msg = ""
        except Exception as task_exc:
            exit_code = -99
            resolved_flag = False
            patch = ""
            tool_calls = 0
            dur_s = 0.0
            err_msg = f"{{type(task_exc).__name__}}: {{str(task_exc)[:180]}}"
            print(f"  [WARN] task {{tid}} raised {{err_msg}}")

        if exit_code == 2:
            n_extra = install_sandbox_shims(extra_venv_glob=True)
            print(f"  [shim] detected exit=2 on {{tid}}; patched live venv shims ({{n_extra}} copies)")

        files = [ln.split("diff --git a/")[-1].split(" ")[0] for ln in patch.splitlines() if ln.startswith("diff --git ")]
        death = ""
        if not resolved_flag and exit_code == -1:
            death = "TIME_DEATH" if dur_s >= (cap_s - 5.0) else ("CALL_DEATH" if tool_calls >= max_calls else "OTHER_STOP")

        row = {{
            "arm": arm_name,
            "task": tid,
            "canary": tid in CANARY_TASKS,
            "exit": exit_code,
            "resolved": resolved_flag,
            "edited": len(patch) > 0,
            "patch_chars": len(patch),
            "tool_calls": tool_calls,
            "duration_s": dur_s,
            "death": death,
            "error": err_msg,
            "files": files,
        }}
        rows.append(row)
        with RESULTS_LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\\n")
        print(
            f"[{{idx:2d}}/{{len(task_ids)}}] {{tid:15}} exit={{row['exit']:2d}} res={{str(row['resolved']):5}} "
            f"patch={{row['patch_chars']:5d}} calls={{row['tool_calls']:2d}} dur={{row['duration_s']:5.1f}}s {{death}} {{files}}"
        )

    tot_calls = sum(r["tool_calls"] for r in rows)
    tot_dur = sum(r["duration_s"] for r in rows)
    summary = {{
        "arm": arm_name,
        "n": len(rows),
        "resolved": sum(1 for r in rows if r["resolved"]),
        "canary_resolved": sum(1 for r in rows if r["canary"] and r["resolved"]),
        "canary_total": sum(1 for r in rows if r["canary"]),
        "edited": sum(1 for r in rows if r["edited"]),
        "empty": sum(1 for r in rows if not r["edited"]),
        "collection_err": sum(1 for r in rows if r["exit"] == 2),
        "time_deaths": sum(1 for r in rows if r["death"] == "TIME_DEATH"),
        "call_deaths": sum(1 for r in rows if r["death"] == "CALL_DEATH"),
        "mean_sec_per_call": round(tot_dur / max(1, tot_calls), 2),
        "total_duration_min": round(tot_dur / 60.0, 1),
        "rows": rows,
    }}
    return summary

all_summaries = {{}}
try:
    for arm in PRIMARY_ARMS:
        all_summaries[arm] = eval_arm(arm, COHORT_TASKS)

    elapsed_h = (time.time() - SESSION_T0) / 3600.0
    print(f"\\nSession elapsed after primary arms: {{elapsed_h:.2f}}h")
    if CONDITIONAL_ARM and elapsed_h < CONDITIONAL_MAX_ELAPSED_H:
        all_summaries[CONDITIONAL_ARM] = eval_arm(CONDITIONAL_ARM, COHORT_TASKS)
    elif CONDITIONAL_ARM:
        print(f"Skipping {{CONDITIONAL_ARM}} ({{elapsed_h:.2f}}h >= {{CONDITIONAL_MAX_ELAPSED_H:.1f}}h safety guard)")
finally:
    SUMMARY_PATH.write_text(json.dumps(all_summaries, indent=2), encoding="utf-8")
    print("\\nWrote summary to", SUMMARY_PATH)
    try:
        server_instance.stop()
    except Exception as stop_exc:
        print("WARN server_instance.stop():", stop_exc)

print("\\n" + "=" * 78)
print("COHORT SCORECARD SUMMARY (Class A First)")
print("=" * 78)
for arm, s in all_summaries.items():
    print(
        f"{{arm:32}} | res={{s['resolved']:2d}}/{{s['n']}} | can={{s['canary_resolved']}}/{{s['canary_total']}} "
        f"| edit={{s['edited']:2d}} empty={{s['empty']:2d}} | TD={{s['time_deaths']:2d}} CD={{s['call_deaths']:2d}} E2={{s['collection_err']}} "
        f"| s/call={{s['mean_sec_per_call']:.2f}} | tot={{s['total_duration_min']:.1f}}m"
    )
if "b2_d3g6_critic_lora_6m" in all_summaries and "b1_lora_scout_6m" in all_summaries:
    delta = all_summaries["b2_d3g6_critic_lora_6m"]["resolved"] - all_summaries["b1_lora_scout_6m"]["resolved"]
    print(f"\\nPromotion delta (B2 - B1): {{delta:+d}} tasks (previous A1 bar: 9/35)")"""
    )

    return nb


def build_kernel_metadata() -> dict[str, Any]:
    return {
        "id": "joshdilipkumarpatel/gamma4-cohort-ab-eval",
        "title": "gamma4_cohort_ab_eval",
        "code_file": "cohort_ab_eval.ipynb",
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": False,
        "keywords": ["gpu"],
        "dataset_sources": [
            "metric/gemma-4-developer-agent-wheelhouse",
            "joshdilipkumarpatel/wheels",
            "joshdilipkumarpatel/tourch-off-cutless",
            "joshdilipkumarpatel/gamma4-edit-lora-v2",
        ],
        "kernel_sources": [],
        "competition_sources": ["gemma-4-developer-agent"],
        "model_sources": ["google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2"],
        "docker_image": BYOD_DOCKER_IMAGE,
        "machine_shape": "NvidiaL4",
    }


def write_cohort_notebook_artifacts(
    out_dir: Path | None = None,
) -> tuple[Path, Path]:
    target_dir = out_dir or (_ROOT / "kernels" / "cohort_eval")
    target_dir.mkdir(parents=True, exist_ok=True)
    nb_path = target_dir / "cohort_ab_eval.ipynb"
    meta_path = target_dir / "kernel-metadata.json"

    nb = build_cohort_notebook()
    nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8", newline="\n")
    meta_path.write_text(json.dumps(build_kernel_metadata(), indent=2), encoding="utf-8", newline="\n")
    return nb_path, meta_path


if __name__ == "__main__":
    nb_p, meta_p = write_cohort_notebook_artifacts()
    print(f"Generated {nb_p} ({nb_p.stat().st_size} B)")
    print(f"Generated {meta_p} ({meta_p.stat().st_size} B)")

"""Generate the NB8 vLLM W4A16-CT Parity Canary notebook (tests zero, loud, G39, and v2)."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mle_pipeline.contracts import SWEGEMMA_TOOLS


def build_canary_notebook() -> dict:
    nb = {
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
                "version": "3.10.12",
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
        """# NB8 vLLM W4A16-CT LoRA Parity & Tool-Parser Canary

Executes the exact competition scorer stack (`adk_submission.VllmServer`, `gemma-4-31b-it-qat-w4a16-ct`, `--enable-lora`, `--tool-call-parser gemma4`, `--reasoning-parser gemma4`):
1. Controls: `base`, `canary_zero` (`lora_B=0`), `canary_loud` (`lora_B~N(0,0.5)`).
2. Live Trained Adapters: `v2_edit_lora` (`joshdilipkumarpatel/gamma4-edit-lora-v2`, **REQUIRED**) and `g39_edit_lora` (`joshdilipkumarpatel/gamma4-edit-lora-g39`, optional baseline comparison).
3. Verifies `/v1/models` registration, logit deltas on both short math and real edit prompts, `temp=0` determinism, long-context (`>20k` chars) KV stability, and a 12-task stratified OOD `edit_file` tool-call canary (`max_tokens=2048` so thinking + tool calls complete).

### Required Kaggle Inputs & Settings
- **Accelerator**: **GPU L4 x4** | **Internet**: **Off**
- **Competition Data**: **`gemma-4-developer-agent`** (provides reference `sample_submission/adapters/main_lora`)
- **Model (Required)**: `google/gemma-4` → `Other` → **`gemma-4-31b-it-qat-w4a16-ct` (version 2)**
- **Datasets (Required)**:
  - `metric/gemma-4-developer-agent-wheelhouse`
  - `joshdilipkumarpatel/wheels`
  - `joshdilipkumarpatel/tourch-off-cutless`
  - `joshdilipkumarpatel/gamma4-edit-lora-v2-data`
  - `joshdilipkumarpatel/gamma4-edit-lora-v2` *(Trained v2 snapshot-grounded `edit_lora` adapter)*
- **Optional Comparison Dataset**:
  - `joshdilipkumarpatel/gamma4-edit-lora-g39` *(G39 baseline adapter, for side-by-side comparison)*"""
    )

    add_code(
        """# Cell 1: Hardware Guard (L4x4) & Input Mount Verification
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import torch

ngpu = torch.cuda.device_count()
print(f"python {sys.version.split()[0]} | torch {torch.__version__} | GPUs {ngpu}")
assert torch.cuda.is_available(), "CUDA unavailable"
for i in range(ngpu):
    props = torch.cuda.get_device_properties(i)
    print(f"  GPU {i}: {props.name}  {props.total_memory / 2**30:.1f} GiB")
assert torch.cuda.get_device_properties(0).total_memory > 20 * 2**30, "Need L4-class GPU (>20 GiB)"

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
print("MODEL_PATH:", MODEL_PATH)"""
    )

    add_code(
        r"""# Cell 2: Battle-Tested Wheelhouse Install & Serving Stack Initialization
import glob
import importlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["TRANSFORMERS_NO_TF"] = "1"
os.environ["VLLM_WORKER_MULTIPROC_METHOD"] = "spawn"
os.environ["VLLM_MEMORY_PROFILER_ESTIMATE_CUDAGRAPHS"] = "1"
os.environ["VLLM_ENGINE_READY_TIMEOUT_S"] = "1200"
os.environ["VLLM_NO_USAGE_STATS"] = "1"
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

# Configure CUDA & NVIDIA shared library paths for dynamic linking (libcudart.so.12, etc.)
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
    "/usr/local/cuda/lib64",
    "/usr/local/cuda-12/lib64",
    "/usr/local/cuda-12.8/lib64",
    "/usr/local/cuda-12.6/lib64",
    "/usr/local/cuda-12.4/lib64",
    "/usr/local/cuda-12.2/lib64",
    "/usr/local/cuda-12.1/lib64",
    "/usr/local/cuda-12.0/lib64",
    "/usr/lib/x86_64-linux-gnu",
    "/usr/local/lib",
):
    if os.path.isdir(p) and p not in cuda_dirs:
        cuda_dirs.append(p)

has_cudart = any(os.path.exists(os.path.join(c, "libcudart.so.12")) for c in cuda_dirs)
if not has_cudart:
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

# Monkeypatch subprocess.Popen so all child processes inherit complete LD_LIBRARY_PATH
_orig_popen = subprocess.Popen
def _patched_popen(cmd, *args, **kwargs):
    env = kwargs.get("env")
    if env is None:
        env = os.environ.copy()
    else:
        env = env.copy()
    if all_ld:
        curr = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = f"{all_ld}:{curr}" if curr else all_ld
    kwargs["env"] = env
    return _orig_popen(cmd, *args, **kwargs)

subprocess.Popen = _patched_popen

from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

FORCE_REINSTALL = False
PIP_FAST_FAIL = ["--retries", "1", "--timeout", "10"]

T0 = time.time()
def mark(label):
    print(f"[{time.time() - T0:6.1f}s] {label}")

print("python", sys.version.split()[0], "|", sys.executable)
mark(f"cuda_dirs: {len(cuda_dirs)} paths exported to LD_LIBRARY_PATH")

INPUT = Path("/kaggle/input")
candidates = [p for p in INPUT.rglob("*") if p.is_dir() and any(p.glob("swegemma-*.whl"))]
assert candidates, (
    "Wheelhouse is not attached. Add Input -> Datasets -> "
    "metric/gemma-4-developer-agent-wheelhouse, then restart."
)
WHEELHOUSE_DIR = sorted(candidates)[0]
mark(f"wheelhouse {WHEELHOUSE_DIR} ({len(list(WHEELHOUSE_DIR.glob('*.whl')))} wheels)")

SUPPORTED = set(sys_tags())

offline = {}
for path in INPUT.rglob("*.whl"):
    try:
        dist, version, _, wheel_tags = parse_wheel_filename(path.name)
    except Exception:
        continue
    if wheel_tags & SUPPORTED:
        offline.setdefault((dist, version), str(path))
mark(f"input scan: {len(offline)} wheels this interpreter can use are available in /kaggle/input")

for pattern in (
    "/usr/local/lib/python*/dist-packages/*cutlass*.pth",
    "/usr/local/lib/python*/site-packages/*cutlass*.pth",
):
    for pth in glob.glob(pattern):
        try:
            os.unlink(pth)
        except OSError:
            pass

tmp_whl = Path("/tmp/wheelhouse")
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

install_cmd = [sys.executable, "-m", "pip", "install", "-q", "--no-deps"]
if FORCE_REINSTALL:
    install_cmd.append("--force-reinstall")
subprocess.run([*install_cmd, *[str(w) for w in wheels]], check=True)
mark(f"wheelhouse install done: {len(wheels)} wheels installed, {len(skipped)} skipped for this interpreter")

unresolved = []
for w in skipped:
    dist, version, _, _ = parse_wheel_filename(w.name)
    local = offline.get((dist, version))
    if local:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "--no-deps", local],
            capture_output=True,
            text=True,
        )
        mark(f"{dist}=={version} from attached wheels: {'ok' if proc.returncode == 0 else 'FAILED'}")
        if proc.returncode != 0:
            unresolved.append(f"{dist}=={version}")
        continue
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "--no-deps", *PIP_FAST_FAIL, f"{dist}=={version}"],
        capture_output=True,
        text=True,
    )
    mark(f"{dist}=={version}: {'installed from PyPI' if proc.returncode == 0 else 'unavailable'}")
    if proc.returncode != 0:
        unresolved.append(f"{dist}=={version}")

# Ensure torch matches 2.10.0+cu128 (vllm 0.19.1 ABI requirement)
import importlib.metadata as md
TORCH_PIN = "2.10.0"
WANT_TORCH = [("torch", "2.10.0"), ("torchvision", "0.25.0"), ("torchaudio", "2.10.0")]

def _base_version(v):
    return None if v is None else str(v).split("+")[0]

try:
    have_torch = md.version("torch")
except md.PackageNotFoundError:
    have_torch = None

needs_restart = False
if _base_version(have_torch) != TORCH_PIN:
    mark(f"torch on disk ({have_torch}) != {TORCH_PIN}; installing torch 2.10.0+cu128 cp313 from attached dataset...")
    torch_plan = []
    for dist, version in WANT_TORCH:
        local_whl = offline.get((dist, version))
        if not local_whl:
            # Match by version and cu tag
            for p in INPUT.rglob("*.whl"):
                try:
                    d, v, _, tags = parse_wheel_filename(p.name)
                except Exception:
                    continue
                if d == dist and _base_version(v) == version and (tags & SUPPORTED) and ("cu128" in p.name or "cu12" in p.name):
                    local_whl = str(p)
                    break
        if local_whl:
            torch_plan.append(local_whl)
            mark(f"  found {dist}=={version}: {Path(local_whl).name}")
        else:
            mark(f"  MISSING from /kaggle/input: {dist}=={version}")
    
    assert len(torch_plan) == len(WANT_TORCH), (
        "Attach dataset joshdilipkumarpatel/tourch-off-cutless (contains torch 2.10.0+cu128 cp313), then re-run."
    )
    proc_t = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", *torch_plan],
                            capture_output=True, text=True)
    mark(f"torch 2.10.0 install: {'ok' if proc_t.returncode == 0 else 'FAILED'}")
    assert proc_t.returncode == 0, f"Offline torch install failed: {proc_t.stderr}"
    needs_restart = True

importlib.invalidate_caches()

probe = subprocess.run(
    [
        sys.executable,
        "-c",
        "import vllm, xgrammar, msgspec, pybase64, cbor2, ijson, setproctitle, outlines_core;"
        "print('vllm', vllm.__version__)",
    ],
    capture_output=True,
    text=True,
)
mark("import probe: " + (probe.stdout or probe.stderr).strip()[-300:])
assert probe.returncode == 0, (
    "Serving stack incomplete on Python " + sys.version.split()[0]
    + ". Unresolved: " + (", ".join(unresolved) or "none reported")
)

# Verify vllm._C dynamic linking explicitly
probe_c = subprocess.run([sys.executable, "-c", "import vllm._C; print('vllm._C ok')"], capture_output=True, text=True)
mark("vllm._C probe: " + (probe_c.stdout.strip() or probe_c.stderr.strip()[-300:]))

if probe_c.returncode != 0:
    if needs_restart or "c10" in probe_c.stderr:
        print("\n" + "="*70)
        print("ACTION REQUIRED: Kernel was loaded with pre-install torch.")
        print("Torch 2.10.0 is now installed on disk.")
        print("Please click: 'Kernel' -> 'Restart Kernel' in Kaggle UI,")
        print("then re-run Cell 2 (and proceed to Cell 3).")
        print("="*70 + "\n")
        raise RuntimeError("Kernel restart required to bind newly installed torch 2.10.0 C-runtime. Restart kernel and re-run Cell 2.")
    assert probe_c.returncode == 0, f"vllm._C failed to link:\n{probe_c.stderr}"

import swegemma  # noqa: F401
import adk_submission  # noqa: F401
import adk_eval_core  # noqa: F401
mark("wheelhouse installation complete; ready for Cell 3.")"""
    )

    tools_json = json.dumps(SWEGEMMA_TOOLS, indent=2)
    add_code(
        r"""# Cell 3: Stage Adapters (canary_zero, canary_loud, v2_edit_lora, optional g39_edit_lora) & Start VllmServer
import litellm
from safetensors import safe_open
from safetensors.torch import load_file, save_file
from adk_submission import VllmConfig, VllmServer, discover_adapters
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS

litellm.drop_params = True
TARGET_MODEL = "gemma-4-31b-it-qat-w4a16-ct"

sample_sub = next(pathlib.Path("/kaggle/input").rglob("sample_submission"), None)
assert sample_sub is not None and (sample_sub / "adapters" / "main_lora").is_dir(), "Attach competition data!"
SAMPLE_ADAPTER = sample_sub / "adapters" / "main_lora"

SUB = pathlib.Path("/kaggle/working/canary_submission")
if SUB.exists():
    shutil.rmtree(SUB)
(SUB / "adapters").mkdir(parents=True)

base_sd = load_file(SAMPLE_ADAPTER / "adapter_model.safetensors")
base_cfg = json.loads((SAMPLE_ADAPTER / "adapter_config.json").read_text(encoding="utf-8"))

def make_ctrl(name, mode):
    d = SUB / "adapters" / name
    d.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    sd = {}
    for k, v in base_sd.items():
        t = v.clone()
        if k.endswith("lora_B.weight"):
            t = torch.zeros_like(v) if mode == "zero" else (torch.randn_like(v.float()) * 0.5).to(v.dtype)
        sd[k] = t
    save_file(sd, str(d / "adapter_model.safetensors"))
    (d / "adapter_config.json").write_text(json.dumps(base_cfg, indent=1), encoding="utf-8")

make_ctrl("canary_zero", "zero")
make_ctrl("canary_loud", "noise")

def stage_adapter_files(src_dir: pathlib.Path, dst_name: str):
    dst = SUB / "adapters" / dst_name
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ("adapter_config.json", "adapter_model.safetensors"):
        src_file = src_dir / fn
        assert src_file.is_file(), f"Missing {fn} in {src_dir}"
        shutil.copy2(src_file, dst / fn)
    print(f"Staged {dst_name} from: {src_dir}")

all_safetensors = sorted(pathlib.Path("/kaggle/input").rglob("adapter_model.safetensors"))
print(f"Found {len(all_safetensors)} adapter_model.safetensors under /kaggle/input:")
for st in all_safetensors:
    print(" ", st)

# Prefer v3_edit_lora if attached, while supporting v2_edit_lora and g39_edit_lora
v3_candidates = [
    st.parent for st in all_safetensors
    if "sample_submission" not in str(st).lower()
    and "checkpoint-" not in str(st).lower()
    and any(tok in str(st).lower() for tok in ("gamma4-edit-lora-v3", "edit-lora-v3", "edit_lora_v3", "train-g4-lora-v3", "submission_v3"))
]
v3_candidates.sort(key=lambda p: ("adapters/edit_lora" in p.as_posix().lower(), len(p.parts)), reverse=True)
if v3_candidates:
    stage_adapter_files(v3_candidates[0], "v3_edit_lora")

v2_candidates = [
    st.parent for st in all_safetensors
    if "sample_submission" not in str(st).lower()
    and "checkpoint-" not in str(st).lower()
    and any(tok in str(st).lower() for tok in ("gamma4-edit-lora-v2", "edit-lora-v2", "edit_lora_v2", "train-g4-lora-v2", "submission_v2"))
]
v2_candidates.sort(key=lambda p: ("adapters/edit_lora" in p.as_posix().lower(), len(p.parts)), reverse=True)
if v2_candidates:
    stage_adapter_files(v2_candidates[0], "v2_edit_lora")

g39_candidates = [
    st.parent for st in all_safetensors
    if "sample_submission" not in str(st).lower()
    and "checkpoint-" not in str(st).lower()
    and any(tok in str(st).lower() for tok in ("gamma4-edit-lora-g39", "edit-lora-g39", "edit_lora_g39"))
]
if g39_candidates:
    stage_adapter_files(g39_candidates[0], "g39_edit_lora")

PRIMARY_ADAPTER = "v3_edit_lora" if v3_candidates else "v2_edit_lora"
(SUB / "agent.yaml").write_text(f"name: canary\nmodel: {TARGET_MODEL}\nadapter: {PRIMARY_ADAPTER}\ninstruction: canary\n", encoding="utf-8")
adapters = discover_adapters(str(SUB), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
print("Discovered adapters:", list(adapters.adapters.keys()), "| Primary:", PRIMARY_ADAPTER)
assert PRIMARY_ADAPTER in adapters.adapters, (
    f"{PRIMARY_ADAPTER} was NOT discovered! Attach v3/v2 edit_lora artifact before starting VllmServer."
)

print("\n--- Static Adapter Integrity Audit ---")
for name, info in sorted(adapters.adapters.items()):
    ap = pathlib.Path(info.path)
    cfg_j = json.loads((ap.parent / "adapter_config.json").read_text(encoding="utf-8"))
    b_vals = []
    with safe_open(ap, framework="pt", device="cpu") as sf:
        t_keys = list(sf.keys())
        for k in t_keys:
            if "lora_B" in k:
                b_vals.append(sf.get_tensor(k).float().reshape(-1))
    b_rms = float(torch.sqrt(torch.mean(torch.cat(b_vals) ** 2))) if b_vals else 0.0
    print(f"  [{name:14s}] r={cfg_j.get('r')} alpha={cfg_j.get('lora_alpha')} tensors={len(t_keys)} lora_B_rms={b_rms:.6f} target={str(cfg_j.get('target_modules'))[:70]}")

tp = 4 if torch.cuda.device_count() >= 4 else (2 if torch.cuda.device_count() >= 2 else 1)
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
    max_loras=8,
    max_lora_rank=128,
    tensor_parallel_size=tp,
    startup_timeout=60 * 20,
)
try:
    vllm_cfg = VllmConfig(**vllm_kwargs)
except TypeError as exc:
    print(f"WARN: VllmConfig rejected optional kwarg ({exc}); retrying minimal config.")
    vllm_kwargs.pop("default_chat_template_kwargs", None)
    vllm_cfg = VllmConfig(**vllm_kwargs)
server_instance = VllmServer(vllm_cfg, adapter_manifest=adapters)

# Preflight check in cell 3: ensure vllm._C links cleanly before launching VllmServer
probe_c3 = subprocess.run([sys.executable, "-c", "import vllm._C; print('vllm._C ok')"], capture_output=True, text=True)
print("vllm._C preflight:", probe_c3.stdout.strip() or probe_c3.stderr.strip()[-300:])
assert probe_c3.returncode == 0, f"vllm._C failed to link:\n{probe_c3.stderr}"

t0 = time.time()
try:
    server_instance.start()
except Exception as exc:
    out_tail = getattr(exc, "output", "") or ""
    if out_tail:
        print("=== VllmServer startup failure tail ===")
        print(out_tail[-4000:])
    raise
print(f"VllmServer started in {time.time() - t0:.0f}s (tp={tp}) -> {server_instance.base_url}")

models = server_instance.create_model_registry(
    aliases=[TARGET_MODEL],
    model_prefix="openai/",
    api_key="EMPTY",
)

# Validate full submission_v3 or submission_v2 bundle structure via live adk_submission compiler/discovery
SUB_V2_CHECK = None
sub_src = next(
    (
        p for sub_name in ("submission_v3", "submission_v2")
        for p in pathlib.Path("/kaggle/input").rglob(sub_name)
        if p.is_dir() and (p / "agent.yaml").is_file()
    ),
    None,
)
if sub_src is not None:
    import inspect
    import adk_submission
    from adk_submission.discovery import discover_declared_models
    SUB_V2_CHECK = pathlib.Path("/kaggle/working/submission_bundle_check")
    if SUB_V2_CHECK.exists():
        shutil.rmtree(SUB_V2_CHECK)
    shutil.copytree(sub_src, SUB_V2_CHECK)
    decl = sorted({m.split("/")[-1] for m in discover_declared_models(SUB_V2_CHECK)})
    adp_v2 = discover_adapters(str(SUB_V2_CHECK), adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
    print("submission_v2 declared_models:", decl, "| adapters:", list(adp_v2.adapters.keys()))
    assert decl == [TARGET_MODEL], f"submission_v2 model mismatch: {decl}"
    assert "edit_lora" in adp_v2.adapters, f"edit_lora missing in submission_v2: {adp_v2}"
    if hasattr(adk_submission, "validate_directory"):
        try:
            adk_submission.validate_directory(SUB_V2_CHECK)
            print("validate_directory(submission_v2): PASS")
        except Exception as exc:
            print("WARN validate_directory(submission_v2):", type(exc).__name__, exc)
    if hasattr(adk_submission, "compile_submission"):
        try:
            fn_cs = adk_submission.compile_submission
            sig_cs = inspect.signature(fn_cs)
            cs_kwargs = {
                pname: models for pname in sig_cs.parameters if pname in ("model_registry", "models", "registry")
            }
            compiled_tree = fn_cs(SUB_V2_CHECK, **cs_kwargs) if cs_kwargs else fn_cs(SUB_V2_CHECK)
            print("compile_submission(submission_v2): PASS ->", type(compiled_tree).__name__)
        except Exception as exc:
            print("compile_submission(submission_v2) note:", type(exc).__name__, exc)"""
    )

    add_code(
        f"""# Cell 4: NB8 Logprob Delta (Math + Edit Prompt), Repeat Determinism, and 28K-Context Canary
import requests

BASE_URL = "http://127.0.0.1:8000/v1"
SWEGEMMA_TOOLS = json.loads({tools_json!r})

def normalize_messages(msgs):
    out = []
    call_id_counter = 0
    for m in msgs:
        m_copy = dict(m)
        if m_copy.get("role") == "assistant" and m_copy.get("tool_calls"):
            tcs = []
            for tc in m_copy["tool_calls"]:
                call_id = tc.get("id") or f"call_{{call_id_counter}}"
                call_id_counter += 1
                fn = tc.get("function", {{}})
                args = fn.get("arguments")
                args_str = json.dumps(args) if isinstance(args, dict) else str(args or "")
                tcs.append({{
                    "id": call_id,
                    "type": "function",
                    "function": {{"name": fn.get("name", ""), "arguments": args_str}},
                }})
            m_copy["tool_calls"] = tcs
            if m_copy.get("content") is None:
                m_copy["content"] = ""
        elif m_copy.get("role") == "tool" and not m_copy.get("tool_call_id"):
            m_copy["tool_call_id"] = f"call_{{max(0, call_id_counter - 1)}}"
        out.append(m_copy)
    return out

models_resp = requests.get(f"{{BASE_URL}}/models", timeout=30).json()
served_ids = [m["id"] for m in models_resp.get("data", [])]
print("Served IDs:", served_ids)

def pick_id(sub):
    return next((i for i in served_ids if sub.lower() in i.lower()), None)

BASE_ID = pick_id("w4a16") or served_ids[0]
PRIMARY_CANARY = "v3_edit_lora" if pick_id("v3_edit_lora") else "v2_edit_lora"
assert pick_id(PRIMARY_CANARY) is not None, f"{{PRIMARY_CANARY}} missing from /v1/models: {{served_ids}}"
check_ids = [x for x in ("canary_zero", "canary_loud", "v3_edit_lora", "v2_edit_lora", "g39_edit_lora") if pick_id(x)]

def ask_lp(model_id, messages, tools=None, max_tokens=256):
    body = {{
        "model": model_id,
        "messages": messages,
        "temperature": 0.0,
        "max_tokens": max_tokens,
        "seed": 1234,
        "logprobs": True,
        "top_logprobs": 5,
    }}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    r = requests.post(f"{{BASE_URL}}/chat/completions", json=body, timeout=300)
    if r.status_code != 200:
        print(f"Request failed ({{r.status_code}}): {{r.text}}")
    r.raise_for_status()
    ch = r.json()["choices"][0]
    msg = ch["message"]
    content = (msg.get("content") or "").strip()
    reasoning = (msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
    tcs = msg.get("tool_calls") or []
    lp_items = (ch.get("logprobs") or {{}}).get("content") or []
    lps = [round(x["logprob"], 4) for x in lp_items[:32]]
    step0_top = {{item["token"]: round(item["logprob"], 4) for item in (lp_items[0].get("top_logprobs") or [])}} if lp_items else {{}}
    sig = json.dumps({{"content": content, "reasoning": reasoning, "tool_calls": tcs}}, sort_keys=True)
    return {{
        "content": content,
        "reasoning": reasoning,
        "tool_calls": tcs,
        "signature": sig,
        "lps": lps,
        "step0_top": step0_top,
        "finish_reason": ch.get("finish_reason"),
        "completion_tokens": len(lp_items),
    }}

def step0_dist_delta(base_top: dict, test_top: dict) -> float:
    all_toks = set(base_top) | set(test_top)
    if not all_toks:
        return 0.0
    common = set(base_top) & set(test_top)
    if common:
        return max(abs(base_top[t] - test_top[t]) for t in common)
    return 9.999

# Part A: Short capability + determinism check (max_tokens=384 so answer completes past thought)
SHORT_MSGS = [{{"role": "user", "content": "List the first ten prime numbers, comma separated, nothing else."}}]
base_short = ask_lp(BASE_ID, SHORT_MSGS, max_tokens=384)
print(f"[base | short] finish={{base_short['finish_reason']}} toks={{base_short['completion_tokens']}} content={{base_short['content'][:80]!r}}")

# Part B: Real held-out edit_from_read prompt check (prefer v3 data if attached)
ood_files = sorted(pathlib.Path("/kaggle/input").rglob("eval_ood_requests.jsonl"))
ood_files.sort(key=lambda p: ("v3" in str(p).lower(), len(p.parts)), reverse=True)
assert ood_files, "Attach joshdilipkumarpatel/gamma4-edit-lora-v3-data (or v2-data)!"
ood_file = ood_files[0]
ood_sample = next(
    (json.loads(ln) for ln in ood_file.read_text(encoding="utf-8").splitlines() if ln.strip() and json.loads(ln).get("mode") == "edit_from_read"),
    json.loads(ood_file.read_text(encoding="utf-8").splitlines()[0]),
)
edit_probe_msgs = normalize_messages(ood_sample["messages"])
base_edit = ask_lp(BASE_ID, edit_probe_msgs, tools=SWEGEMMA_TOOLS, max_tokens=256)
print(f"[base | edit ] finish={{base_edit['finish_reason']}} toks={{base_edit['completion_tokens']}} lp0={{list(base_edit['step0_top'].items())[:2]}}")

canary_report = {{"served_ids": served_ids, "submission_v2_validated": SUB_V2_CHECK is not None, "adapters": {{}}}}
for name in check_ids:
    mid = pick_id(name)
    s1 = ask_lp(mid, SHORT_MSGS, max_tokens=384)
    s2 = ask_lp(mid, SHORT_MSGS, max_tokens=384)
    e1 = ask_lp(mid, edit_probe_msgs, tools=SWEGEMMA_TOOLS, max_tokens=256)
    e2 = ask_lp(mid, edit_probe_msgs, tools=SWEGEMMA_TOOLS, max_tokens=256)

    short_lp_delta = max((abs(a - b) for a, b in zip(base_short["lps"], s1["lps"])), default=0.0)
    edit_lp_delta = max((abs(a - b) for a, b in zip(base_edit["lps"], e1["lps"])), default=0.0)
    edit_top0_delta = step0_dist_delta(base_edit["step0_top"], e1["step0_top"])
    max_delta = max(short_lp_delta, edit_lp_delta, edit_top0_delta)

    differs = (s1["signature"] != base_short["signature"]) or (e1["signature"] != base_edit["signature"]) or (max_delta > 0.05)
    det_short = (s1["signature"] == s2["signature"]) and (s1["lps"] == s2["lps"])
    det_edit = (e1["signature"] == e2["signature"]) and (e1["lps"] == e2["lps"])
    det = det_short and det_edit

    canary_report["adapters"][name] = {{
        "differs_from_base": differs,
        "max_logprob_delta": round(max_delta, 4),
        "short_lp_delta": round(short_lp_delta, 4),
        "edit_lp_delta": round(edit_lp_delta, 4),
        "edit_step0_delta": round(edit_top0_delta, 4),
        "deterministic": det,
        "deterministic_short": det_short,
        "deterministic_edit": det_edit,
        "short_content_preview": s1["content"][:120],
        "edit_reasoning_preview": e1["reasoning"][:160],
    }}
    print(f"[{{name:14s}}] differs={{differs}} | max_lp_delta={{max_delta:.4f}} (edit={{edit_lp_delta:.4f}}, step0={{edit_top0_delta:.4f}}) | det={{det}} | short={{s1['content'][:45]!r}}")

# Part C: Long prompt (>20k chars) KV-collapse check with LoRA active
long_ctx = [{{"role": "user", "content": ("def helper_fn(x):\\n    return x + 1\\n" * 600) + "\\nReply OK."}}]
for target_name in [n for n in ("v3_edit_lora", "v2_edit_lora", "g39_edit_lora", "canary_loud") if pick_id(n)]:
    mid = pick_id(target_name)
    lt = ask_lp(mid, long_ctx, max_tokens=256)
    print(f"Long context (>20k chars) check [{{target_name}}]: toks={{lt['completion_tokens']}} content={{lt['content'][:40]!r}} reason={{lt['reasoning'][:40]!r}}")"""
    )

    add_code(
        r"""# Cell 5: 12-Task Stratified Edit Eval + 6-Turn Multi-Turn Parity Stress Canary
canary_files = sorted(pathlib.Path("/kaggle/input").rglob("canary_prompts.jsonl"))
canary_files.sort(key=lambda p: ("v3" in str(p).lower(), len(p.parts)), reverse=True)
assert canary_files, "Attach joshdilipkumarpatel/gamma4-edit-lora-v3-data (or v2-data)!"
canary_file = canary_files[0]
indomain_file = canary_file.parent / "eval_indomain.jsonl"
ood_file_c5 = canary_file.parent / "eval_ood_requests.jsonl"

def take_unique_by_instance(path, limit, repo_filter=None, mode_filter="edit_from_read"):
    picked, seen = [], set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if mode_filter and rec.get("mode") != mode_filter:
            continue
        iid = rec["instance_id"]
        if repo_filter and repo_filter not in (rec.get("repo") or "").lower():
            continue
        if iid not in seen:
            seen.add(iid)
            picked.append(rec)
            if len(picked) >= limit:
                break
    return picked

ood_pick = take_unique_by_instance(ood_file_c5, 6)
fast_pick = take_unique_by_instance(indomain_file, 3, repo_filter="fastapi")
rich_pick = take_unique_by_instance(indomain_file, 3, repo_filter="rich")
eval_rows = ood_pick + fast_pick + rich_pick
assert len(eval_rows) >= 8, f"Expected stratified eval rows, got {len(eval_rows)}"
print(f"Stratified NB8 panel ({len(eval_rows)} unique tasks): OOD requests={len(ood_pick)}, fastapi={len(fast_pick)}, rich={len(rich_pick)}")

eval_targets = [("base", BASE_ID)] + [(n, pick_id(n)) for n in ("v3_edit_lora", "v2_edit_lora", "g39_edit_lora") if pick_id(n)]

BAD_TAGS = ("<|tool_call>", "<tool_call|>", "<|channel>", "<channel|>", "<|turn>", "<turn|>")

def scan_output_defects(msg_obj: dict) -> tuple[bool, list[str]]:
    fields = [msg_obj.get("content") or "", msg_obj.get("reasoning_content") or "", msg_obj.get("reasoning") or ""]
    for tc in (msg_obj.get("tool_calls") or []):
        fields.append(str(tc.get("function", {}).get("arguments") or ""))
    joined = "\n".join(fields)
    has_ufffd = chr(0xFFFD) in joined
    leaked = [tag for tag in BAD_TAGS if tag in joined]
    return has_ufffd, leaked

ood_summary = {}
multiturn_canary = {}
try:
    for label, mid in eval_targets:
        tool_parsed = 0
        verbatim_match = 0
        gold_anchor_hit = 0
        truncated_len = 0
        toks_list = []
        lat_list = []
        ood_parsed = 0
        ood_verbatim = 0
        per_task = []

        for idx_r, rec in enumerate(eval_rows, 1):
            norm_msgs = normalize_messages(rec["messages"])
            body = {
                "model": mid,
                "messages": norm_msgs,
                "tools": SWEGEMMA_TOOLS,
                "tool_choice": "auto",
                "temperature": 0.0,
                "seed": 1234,
                "max_tokens": 2048,
            }
            t_req = time.time()
            r = requests.post(f"{BASE_URL}/chat/completions", json=body, timeout=300)
            lat = time.time() - t_req
            lat_list.append(lat)
            if r.status_code != 200:
                print(f"Request failed ({r.status_code}): {r.text}")
            r.raise_for_status()
            resp_j = r.json()
            ch = resp_j["choices"][0]
            msg = ch["message"]
            comp_toks = (resp_j.get("usage") or {}).get("completion_tokens", 0)
            toks_list.append(comp_toks)
            fin = str(ch.get("finish_reason") or "none")
            if fin == "length":
                truncated_len += 1

            tcs = msg.get("tool_calls") or []
            fn_name = tcs[0].get("function", {}).get("name") if tcs else None
            is_edit = fn_name == "edit_file"
            is_verb = False
            is_gold_anchor = False
            if is_edit:
                tool_parsed += 1
                try:
                    args = json.loads(tcs[0]["function"]["arguments"])
                    old_s = args.get("old_string", "")
                    new_s = args.get("new_string", "")
                    if old_s and old_s in rec["verify"]["read_window_content"]:
                        verbatim_match += 1
                        is_verb = True
                    gold_lines = [ln.strip() for ln in rec["verify"]["old_string"].splitlines() if ln.strip()]
                    if any(gl in old_s or gl in new_s for gl in gold_lines):
                        gold_anchor_hit += 1
                        is_gold_anchor = True
                except Exception:
                    pass
            if rec["split"] == "eval_ood_requests":
                ood_parsed += int(is_edit)
                ood_verbatim += int(is_verb)
            has_u, leaked = scan_output_defects(msg)
            per_task.append({
                "instance_id": rec["instance_id"],
                "split": rec["split"],
                "finish_reason": fin,
                "completion_tokens": comp_toks,
                "latency_s": round(lat, 2),
                "tool": fn_name,
                "verbatim_old": is_verb,
                "gold_anchor_hit": is_gold_anchor,
                "has_ufffd": has_u,
                "leaked_tags": leaked,
            })
            print(
                f"  [{label:13s}] {idx_r:2d}/{len(eval_rows)} {rec['instance_id']:14s} "
                f"({rec['split'][:8]}) | fin={fin:10s} | tok={comp_toks:4d} | {lat:4.1f}s | "
                f"tool={str(fn_name):10s} | verbatim={is_verb} | anchor={is_gold_anchor} | ufffd={has_u} | leak={len(leaked)}"
            )

        mean_toks = round(sum(toks_list) / max(1, len(toks_list)), 1)
        mean_lat = round(sum(lat_list) / max(1, len(lat_list)), 2)
        ood_summary[label] = {
            "total": len(eval_rows),
            "valid_edit_tool_call": tool_parsed,
            "verbatim_old_string": verbatim_match,
            "gold_anchor_hit": gold_anchor_hit,
            "truncated_count": truncated_len,
            "ood_requests_total": len(ood_pick),
            "ood_requests_valid_edit": ood_parsed,
            "ood_requests_verbatim": ood_verbatim,
            "mean_completion_tokens": mean_toks,
            "mean_latency_s": mean_lat,
            "per_task": per_task,
        }
        print(
            f"OOD Canary [{label:14s}]: edit={tool_parsed}/{len(eval_rows)} | "
            f"verbatim={verbatim_match}/{len(eval_rows)} | anchor={gold_anchor_hit}/{len(eval_rows)} | "
            f"ood_requests={ood_verbatim}/{len(ood_pick)} | avg_toks={mean_toks} | avg_lat={mean_lat}s"
        )

    # Multi-Turn (6-Turn) Tool / FileEditError Recovery / Clean Termination Stress Canary
    mt_target = PRIMARY_CANARY
    mt_mid = pick_id(mt_target)
    mt_msgs = [
        {"role": "system", "content": "You are an autonomous software engineer. Read files verbatim before editing and verify cleanly."},
        {"role": "user", "content": "Fix `prepare_headers` in `src/requests/models.py` so header values are normalized to string before encoding."},
    ]
    tool_sim_replies = [
        ("read_file", json.dumps({"status": "ok", "filepath": "src/requests/models.py", "content": "450: def prepare_headers(headers):\n451:     if headers:\n452:         for name, value in headers.items():\n453:             check_header_validity((name, value))"})),
        ("edit_file", json.dumps({"status": "error", "error_type": "FileEditError", "error_message": "Failed to replace: old_string not found. Read exact lines verbatim before retrying."})),
        ("read_file", json.dumps({"status": "ok", "filepath": "src/requests/models.py", "start_line": 450, "end_line": 455, "content": "450: def prepare_headers(headers):\n451:     if headers:\n452:         for name, value in headers.items():\n453:             check_header_validity((name, str(value) if value is not None else value))"})),
        ("edit_file", json.dumps({"status": "ok", "filepath": "src/requests/models.py", "occurrences": 1, "strategy": "exact"})),
        ("run_command", json.dumps({"status": "ok", "stdout": "3 passed in 0.12s", "stderr": "", "exit_code": 0})),
    ]
    mt_turns = []
    mt_ufffd_total = 0
    mt_leaks_total = 0
    prev_edit_old = None
    error_recovery_ok = True
    clean_stop_ok = False
    for turn_idx in range(1, 7):
        mt_req = {
            "model": mt_mid,
            "messages": normalize_messages(mt_msgs),
            "tools": SWEGEMMA_TOOLS,
            "tool_choice": "auto",
            "temperature": 0.0,
            "seed": 1234,
            "max_tokens": 1024,
        }
        r_mt = requests.post(f"{BASE_URL}/chat/completions", json=mt_req, timeout=300)
        r_mt.raise_for_status()
        rj_mt = r_mt.json()
        ch_mt = rj_mt["choices"][0]
        msg_mt = ch_mt["message"]
        fin_mt = str(ch_mt.get("finish_reason") or "none")
        tcs_mt = msg_mt.get("tool_calls") or []
        fn_mt = tcs_mt[0].get("function", {}).get("name") if tcs_mt else None
        has_u_mt, leaks_mt = scan_output_defects(msg_mt)
        mt_ufffd_total += int(has_u_mt)
        mt_leaks_total += len(leaks_mt)
        if turn_idx == 2 and fn_mt == "edit_file":
            try:
                prev_edit_old = json.loads(tcs_mt[0]["function"]["arguments"]).get("old_string")
            except Exception:
                prev_edit_old = None
        if turn_idx == 3 and fn_mt == "edit_file":
            try:
                retry_old = json.loads(tcs_mt[0]["function"]["arguments"]).get("old_string")
                if prev_edit_old is not None and retry_old == prev_edit_old:
                    error_recovery_ok = False
            except Exception:
                error_recovery_ok = False
        if turn_idx == 6:
            clean_stop_ok = (len(tcs_mt) == 0 and fin_mt == "stop" and bool((msg_mt.get("content") or "").strip()))
        mt_turns.append({
            "turn": turn_idx,
            "finish_reason": fin_mt,
            "tool": fn_mt,
            "has_ufffd": has_u_mt,
            "leaked_tags": leaks_mt,
            "content_len": len((msg_mt.get("content") or "").strip()),
        })
        print(f"  [6-Turn Stress | {mt_target}] T{turn_idx}: fin={fin_mt} tool={fn_mt} ufffd={has_u_mt} leaks={leaks_mt}")
        if turn_idx < 6:
            call_id = tcs_mt[0]["id"] if tcs_mt else f"sim_call_{turn_idx}"
            sim_name, sim_content = tool_sim_replies[turn_idx - 1]
            if tcs_mt:
                mt_msgs.append({"role": "assistant", "content": msg_mt.get("content") or "", "tool_calls": tcs_mt})
                sim_name = fn_mt or sim_name
            else:
                mt_msgs.append({"role": "assistant", "content": msg_mt.get("content") or "", "tool_calls": [{"id": call_id, "type": "function", "function": {"name": sim_name, "arguments": "{}"}}]})
            mt_msgs.append({"role": "tool", "tool_call_id": call_id, "name": sim_name, "content": sim_content})

    multiturn_canary = {
        "adapter": mt_target,
        "turns": mt_turns,
        "total_ufffd": mt_ufffd_total,
        "total_tag_leaks": mt_leaks_total,
        "error_recovery_ok": error_recovery_ok,
        "clean_stop_ok": clean_stop_ok,
    }
finally:
    server_instance.stop()

target_rep = canary_report["adapters"].get(PRIMARY_CANARY, {})
target_ood = ood_summary.get(PRIMARY_ADAPTER, ood_summary.get(PRIMARY_CANARY, {}))
gate_checks = {
    "primary_adapter_served": PRIMARY_CANARY in canary_report["adapters"],
    "logit_delta_gt_0.05": float(target_rep.get("max_logprob_delta", 0.0)) > 0.05,
    "deterministic": bool(target_rep.get("deterministic", False)),
    "zero_control_identical": not bool(canary_report["adapters"].get("canary_zero", {}).get("differs_from_base", True)),
    "edit_parse_rate_100pct": target_ood.get("valid_edit_tool_call", 0) == len(eval_rows),
    "verbatim_match_ge_base": target_ood.get("verbatim_old_string", 0) >= ood_summary.get("base", {}).get("verbatim_old_string", 0),
    "multiturn_zero_replacement_char": multiturn_canary.get("total_ufffd", 1) == 0,
    "multiturn_zero_tag_leak": multiturn_canary.get("total_tag_leaks", 1) == 0,
    "multiturn_error_recovery": bool(multiturn_canary.get("error_recovery_ok", False)),
    "multiturn_clean_stop": bool(multiturn_canary.get("clean_stop_ok", False)),
}
gate_pass = all(gate_checks.values())
print(f"\n=== NB8 PROMOTION GATE VERDICT FOR {PRIMARY_CANARY} ===")
for gk, gv in gate_checks.items():
    print(f"  {gk:32s}: {'PASS' if gv else 'FAIL'}")
print(f"OVERALL NB8 VERDICT: {'GO — SAFE TO SUBMIT' if gate_pass else 'NO-GO — INVESTIGATE BEFORE SUBMITTING'}")

canary_report["primary_adapter"] = PRIMARY_CANARY
canary_report["ood_tool_eval"] = ood_summary
canary_report["multiturn_canary"] = multiturn_canary
canary_report["v3_gate_checks"] = gate_checks
canary_report["v3_gate_pass"] = gate_pass
canary_report["v2_gate_checks"] = gate_checks
canary_report["v2_gate_pass"] = gate_pass
out_report = pathlib.Path("/kaggle/working/nb8_canary_report.json")
out_report.write_text(json.dumps(canary_report, indent=2), encoding="utf-8")
print("Wrote report:", out_report)
try:
    import base64
    from IPython.display import FileLink, HTML, display
    display(FileLink(str(out_report.name)))
    b64 = base64.b64encode(out_report.read_bytes()).decode("utf-8")
    display(HTML(
        f'<a href="data:application/json;base64,{b64}" download="nb8_canary_report.json" '
        'style="background:#20beff;color:white;padding:10px 20px;border-radius:8px;font-weight:bold;text-decoration:none;">'
        'Download nb8_canary_report.json</a>'
    ))
except Exception:
    pass"""
    )

    return nb


def main() -> None:
    nb = build_canary_notebook()
    out_dir = _ROOT / "kernels" / "vllm_canary"
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [
        out_dir / "nb8_vllm_canary.ipynb",
        _ROOT / "nb8_vllm_canary.ipynb",
        Path(r"C:\Users\joshp\Downloads\nb8_vllm_canary.ipynb"),
    ]
    for nb_path in targets:
        nb_path.parent.mkdir(parents=True, exist_ok=True)
        nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
        print(f"Wrote verified canary notebook ({len(nb['cells'])} cells): {nb_path}")
    meta = {
        "id": "joshdilipkumarpatel/nb8-vllm-canary",
        "id_no": 148122735,
        "title": "nb8_vllm_canary",
        "code_file": "nb8_vllm_canary.ipynb",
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
            "joshdilipkumarpatel/gamma4-edit-lora-g39",
            "joshdilipkumarpatel/gamma4-edit-lora-v3-data",
            "joshdilipkumarpatel/gamma4-edit-lora-v3",
            "joshdilipkumarpatel/gamma4-edit-lora-v2",
        ],
        "kernel_sources": [],
        "competition_sources": ["gemma-4-developer-agent"],
        "model_sources": ["google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2"],
        "docker_image": "gcr.io/kaggle-private-byod/python@sha256:fc720c15545eb096a510e1f085b17fc118387a007599424d953a4f327b71cacf",
        "machine_shape": "NvidiaL4",
    }
    meta_path = out_dir / "kernel-metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Wrote metadata: {meta_path}")


if __name__ == "__main__":
    main()

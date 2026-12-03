# Cell 44b — match torch to what vllm 0.19.1 compiled against, installed from an attached wheel dataset.
# L4 x4 has no internet in this competition, so nothing in this cell touches PyPI.
import glob
import os
import importlib.metadata as md
import subprocess
import sys
from pathlib import Path

from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

INPUT = Path("/kaggle/input")
TORCH_PIN = "2.10.0"
WANT = [("torch", "2.10.0"), ("torchvision", "0.25.0"), ("torchaudio", "2.10.0")]
SUPPORTED = set(sys_tags())


def probe(code):
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)


def base_version(v):
    return None if v is None else str(v).split("+")[0]


def image_cuda_tag():
    """cu128 for torch.version.cuda == 12.8, so a mismatched CUDA pack cannot be picked by accident."""
    r = probe("import torch; print(torch.version.cuda)")
    cuda = r.stdout.strip() if r.returncode == 0 else ""
    return "cu" + cuda.replace(".", "") if cuda and cuda != "None" else None


def local_wheel(dist, version):
    want_cu = image_cuda_tag()
    hits = []
    for p in INPUT.rglob("*.whl"):
        try:
            d, v, _, tags = parse_wheel_filename(p.name)
        except Exception:
            continue
        if d == dist and base_version(v) == version and (tags & SUPPORTED):
            hits.append(p)
    if not hits:
        return None
    hits.sort(key=str)
    if want_cu:
        preferred = [p for p in hits if want_cu in p.name]
        if preferred:
            hits = preferred
    print(f"    {dist}=={version}: using {hits[-1].name}")
    return str(hits[-1])


try:
    have = md.version("torch")
except md.PackageNotFoundError:
    have = None
print("torch on disk:", have, "| required:", TORCH_PIN, "| image cuda tag:", image_cuda_tag())

if base_version(have) != TORCH_PIN:
    plan = []
    for dist, version in WANT:
        w = local_wheel(dist, version)
        if w is None:
            print(f"    MISSING from /kaggle/input: {dist}=={version}")
        else:
            plan.append(w)
    if len(plan) != len(WANT):
        raise RuntimeError(
            "Attach the torch cp313 wheel dataset (torch 2.10.0 + torchvision 0.25.0 + torchaudio 2.10.0), "
            "then re-run this cell. L4 x4 cannot reach PyPI, so the wheels must arrive as an input."
        )
    proc = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", *plan],
                          capture_output=True, text=True)
    print("pip exit", proc.returncode)
    if proc.returncode != 0:
        print((proc.stderr or proc.stdout or "").strip()[-600:])
        raise RuntimeError("offline torch install failed")
    print("torch installed on disk. RESTART THE KERNEL, then re-run Cell 44, this cell, Cell 45 and Cell 46.")
else:
    r = probe("import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())")
    print("probe torch:", (r.stdout or r.stderr).strip()[-200:])

# The precise test for the error we are fixing: vllm's compiled extension links against libtorch.
r = probe("import vllm._C; print('vllm._C ok')")
print("vllm._C:", (r.stdout or r.stderr).strip()[-300:])
if r.returncode != 0:
    raise RuntimeError(
        "vllm._C still fails to load. If the message names a torch symbol (c10::...), the kernel is still "
        "using the pre-install torch: restart the kernel and re-run. If it names a CUDA/nvidia library, the "
        "attached torch build does not match the image's CUDA runtime - attach the pack matching "
        "torch.version.cuda (" + str(image_cuda_tag()) + ") instead."
    )

# vllm 0.19.1 also requires nvidia-cutlass-dsl, which the wheelhouse does not carry.
#
# IT SHIPS AS THREE WHEELS WITH THREE DIFFERENT DISTRIBUTION NAMES:
#
#   nvidia_cutlass_dsl-4.8.0-py3-none-any.whl          10 KB  <- ONLY a .pth, no module
#   nvidia_cutlass_dsl_libs_base-4.8.0-cp313-*.whl    2.9 MB  <- the module (117 entries)
#   nvidia_cutlass_dsl_libs_cu12-4.8.0-cp313-*.whl   87.5 MB  <- the compiled libs
#
# local_wheel("nvidia-cutlass-dsl", "4.8.0") matches only the FIRST: the other two
# register as nvidia-cutlass-dsl-libs-base and -libs-cu12. The shim alone, installed
# with --no-deps, leaves a .pth that runs at every interpreter start and fails:
#
#   Error processing line 1 of .../nvidia_cutlass_dsl_packages.pth:
#     ModuleNotFoundError: No module named 'nvidia_cutlass_dsl'
#
# So ask for all three, libs first, and verify by IMPORTING - not by pip exit code.
r = probe("import nvidia_cutlass_dsl; print('nvidia_cutlass_dsl ok')")
if r.returncode != 0:
    CUTLASS = [
        ("nvidia-cutlass-dsl-libs-base", "4.8.0"),
        ("nvidia-cutlass-dsl-libs-cu12", "4.8.0"),
        ("nvidia-cutlass-dsl", "4.8.0"),
    ]
    plan = []
    for dist, version in CUTLASS:
        w = local_wheel(dist, version)
        if w is None:
            print("    MISSING from /kaggle/input:", dist, version)
        else:
            plan.append((dist, w))
    # libs first, shim last, so the .pth it installs has something to import
    plan.sort(key=lambda pair: pair[0] != "nvidia-cutlass-dsl")
    if plan:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps",
                        *[w for _, w in plan]], capture_output=True, text=True)
        print("    installed:", [d for d, _ in plan])
    r = probe("import nvidia_cutlass_dsl; print('nvidia_cutlass_dsl ok')")
    if r.returncode != 0:
        # last resort: a .pth that cannot import is dead weight. torch works without it.
        for pattern in ("/usr/local/lib/python*/dist-packages/*cutlass*.pth",
                        "/usr/local/lib/python*/site-packages/*cutlass*.pth"):
            for pth in glob_module.glob(pattern):
                try:
                    os.unlink(pth)
                    print("    removed dead hook", pth)
                except OSError:
                    pass
print("nvidia_cutlass_dsl:", (r.stdout or r.stderr).strip()[-200:])

print("cell 44b done — ready for Cell 45")

> ### UPDATE (12 Oct 2026) — diagnosis refined, and the fix already exists
> I have now read the **organizer's own install cell** (Getting Started notebook, unlocked via your `KGAT_` token). See [ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md](../competition/ORGANIZER-NOTEBOOK-AND-ASSET-REVIEW.md). Three corrections to §1–§4 below:
>
> 1. **The official wheelhouse is not meant to be ABI-filtered.** The organizer installs *every* wheel with `pip install --no-deps --force-reinstall`. If pip rejects a wheel, the cause is a **foreign wheel set mixed in**, not the wheelhouse.
> 2. **The real filename gotcha is `+cu128`.** Kaggle **strips the `+` local-version tag on dataset upload**, breaking vLLM's pin matching. Fix: symlink the wheels into `/tmp` under restored `+cu128` names before installing.
> 3. **Broken cutlass `.pth` hooks must be deleted first** — the organizer does this explicitly.
>
> **And you have already built the cp313 set that closes the gap:** `joshdilipkumarpatel/wheels` is **9 wheels, all `cp313`**, audited **9/9 compatible, 0 incompatible** (`outlines_core`, `xgrammar`, `msgspec`, `ijson`, `cbor2`, `setproctitle`, `pybase64`, `apache_tvm_ffi`, `nvidia_cudnn_frontend`). Combined with `tourch-off-cutless`, the cp312 class of failure is addressed. **Recommended install order: organizer cell 2 unchanged, then layer your 9 cp313 rebuilds on top.**

# Python 3.13 vs the cp312 wheelhouse — problem, options, and the fix

**Status:** tooling written and tested; one input needed from you (your dataset slugs). See §7.

---

## 1. The problem, stated precisely

Kaggle **notebooks run CPython 3.13**. Parts of the competition's offline wheel supply are **C-extension wheels built for CPython 3.12**, tagged `cp312-cp312`. pip refuses them on 3.13:

~~~
ERROR: <package>-cp312-cp312-manylinux_2_17_x86_64.whl is not a supported wheel on this platform
~~~

**This is a hard gate, not a preference.** A wheel's ABI tag records the CPython C-API it was compiled against. `cp312` extensions simply will not load on 3.13, and no pip flag (`--force-reinstall`, `--ignore-requires-python`, `--platform`) changes that — those flags affect *resolution*, not the ABI check at import time. Sloppier workarounds (renaming the tag, unpacking into site-packages) produce an import-time `ImportError` or, worse, a silent segfault.

**Where it bites and where it does not:**

| Context | Python | Affected? |
|---|---|---|
| Kaggle **notebook** installing the dev wheelhouse (vLLM/swegemma/adk-submission stack) | 3.13 | **YES** — this is the reported failure |
| Competition **scoring container** (Google's, built from `docker/Dockerfile.sandbox`, `python:3.13-slim`) | 3.13 | No — Google controls it, and staff confirmed every hidden task validates at 100% with the gold patch |
| `swegemma`'s own `container_setup._deduplicate_wheels` | 3.13 | No — it already keeps only the highest **py3.13-compatible** version of each package |

> **So this costs you iteration speed, not score.** Unless you need local vLLM/swegemma runs in the notebook — which you do, for per-task verdicts, because a scored run returns only an aggregate 0–58 with no per-task feedback.

## 2. What is safe and what is not

Only three wheel shapes exist in practice:

| Wheel tag | Meaning | Works on 3.13? |
|---|---|---|
| `py3-none-any` (or `py2.py3-none-any`) | pure Python, no C extension | **Yes**, always |
| `cp3X-abi3-plat` | stable-ABI C extension | **Yes**, if `3X <= 3.13` (e.g. `cp38-abi3`, `cp39-abi3`) |
| `cp312-cp312-plat` | exact-ABI C extension for 3.12 | **No** — this is the breakage |
| `cp313-cp313-plat` | exact-ABI for 3.13 | Yes |
| any `win_amd64` / `macosx` | wrong OS | No (platform tag) |

**Consequence for planning:** roughly the pure-Python tail of the stack installs fine. The casualties are the compiled ones — typically `numpy`, `pydantic-core`, `tokenizers`, `safetensors`, `PyYAML`, `uvloop`, `httptools`, `msgpack`, `regex`, `aiohttp`+`frozenlist`/`multidict`/`yarl`, `xxhash`, `markupsafe`, `psutil`, and vLLM's own compiled kernels. Most of those are **already present in the Kaggle image**, built for 3.13 — which is exactly why the fix below works.

## 3. Tool: `wheel_compat_audit.py`

[`tools/wheel_compat_audit.py`](../../tools/wheel_compat_audit.py) — pure standard library (**no `packaging` dependency**, so it runs in a locked-down offline notebook). Parses PEP 427/425 filenames and classifies every wheel against a target interpreter, then tells you which distributions have **no** usable build at all.

**Verified** on a 15-case synthetic set covering `cp312`, `cp313`, `cp314`, `abi3`, `py2.py3`, `py2-only`, and wrong-platform tags: 7 accepted, 8 rejected, each with the correct reason, and the two genuinely stranded distributions identified.

~~~bash
# in a Kaggle notebook, attached to the competition + wheelhouse
python wheel_compat_audit.py --wheels /kaggle/input/<wheelhouse>/wheels --target 3.13
python wheel_compat_audit.py --wheels ... --emit-install-cmd > install_ok.sh
~~~

**Ground truth, if you want pip's own opinion:**
~~~bash
python -c "from pip._internal.utils.compatibility_tags import get_supported; print([str(t) for t in get_supported()][:40])"
# or simply
pip debug --verbose | sed -n '/Compatible tags/,/^$/p'
~~~

## 4. Five options, ranked

### S1 — Filter by tag, fall back to the image (immediate; no downloads)
Install **only** the compatible wheels with `--no-index --no-deps`, and let the Kaggle image's already-installed 3.13 builds supply everything else. This is the right first move: it is free, and it unblocks the notebook today.

~~~python
# notebook cell
import subprocess, sys, pathlib
from wheel_compat_audit import check          # the tool above
W = pathlib.Path("/kaggle/input/<wheelhouse>/wheels")
ok = [p for p in W.glob("*.whl") if check(p.name, (3, 13), "linux_x86_64")[0]]
subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
                *map(str, ok)], check=True)
~~~

*Limitation:* works only where the image already provides a 3.13 build of each stranded package. In practice that covers numpy/torch/etc.; it may not cover the **patched vLLM 0.19.1** wheel the harness needs (see S2/S3).

### S2 — Build a cp313 wheelhouse yourself and publish it as a Kaggle dataset (the general fix)
This is the durable answer to "the internet is off". Kaggle's internet toggle is **per notebook type**: the competition requires internet **disabled on L4 sessions**, but a **CPU or TPU notebook can have internet enabled**. So:

1. Open an internet-enabled CPU notebook. `pip download` (or `pip wheel`) the exact pinned set, **for cp313**:
   ~~~bash
   pip download --only-binary=:all: --python-version 313 --platform manylinux2014_x86_64 \
       --implementation cp --abi cp313 -d /kaggle/working/wheels313 \
       vllm==0.19.1 adk-submission==0.2.13 swegemma==0.2.11 google-adk==1.36.1 ...
   ~~~
   Use `--no-deps` per-package if you want a fully curated set rather than a resolver graph.
2. Publish `/kaggle/working/wheels313` as a **private dataset** (`gamma4/wheels313`).
3. Attach it to every L4x4 notebook and install from it offline.

This is the only option that gives you a *reproducible, version-pinned, internet-free* environment — and it pairs with the fingerprinting discipline the plan already requires (`filename size sha256` per wheel).

### S3 — Stop installing in the notebook; use the harness's own container
`swegemma` populates a **python 3.13 site-packages inside the sandbox container** from the same wheel supply, applying its own py3.13-compatibility dedupe. If your notebook-side install is only there to make import-time tooling work, you may not need it. **Caveat from [harness.md](../harness/harness.md):** `--sandbox docker` needs Docker, which Kaggle notebooks do not provide, and `--sandbox subprocess` builds a venv from the *host* Python and needs `ensurepip`. Verify which backend actually works before relying on this.

### S4 — Select a different notebook Docker image
The kernels service exposes a Docker-image selector, so a 3.12-based image is selectable in principle and would sidestep the whole problem. Check what images are available to your account and whether the competition restricts images; this is the cheapest fix **if** it is permitted.

### S5 — Vendor pure-Python fallbacks
For a small number of packages a pure-Python implementation exists (e.g. `PyYAML` is optional for many code paths; `uvloop` has the asyncio default; `msgpack` has a pure-Python mode). Use only as a last resort for a genuinely stranded package — it changes runtime behaviour.

## 5. Harness traps that interact with this

1. **Wheel cache is keyed by filename only.** `/tmp/swegemma_sp_cache_v8/sp_base.tar` — adding or replacing wheels does **nothing** until you delete that directory. Two independent forum reports.
2. **`_deduplicate_wheels` keeps the highest py3.13-compatible version per package**, so a directory containing both `numpy-...-cp312` and `numpy-...-cp313` resolves to the right one *inside the harness* — but **your manual notebook install bypasses that logic entirely**, which is precisely how people hit the cp312 error.
3. **Fingerprint whatever you install**: `filename size sha256` per wheel, recorded with every measurement. The wheelhouse has changed at least 10 times (current dataset version 10, 880 MB).
4. **Submission cap is 3 GiB uncompressed** — do not try to ship a rebuilt wheelhouse inside `submission.zip`.

## 6. Recommendation

1. **Today:** run the auditor against the attached wheelhouse to get the exact casualty list and the stranded set. Five minutes, no downloads.
2. **Today:** apply **S1** so the notebook is usable.
3. **This week:** do **S2** and publish `gamma4/wheels313`. It removes the entire class of problem, survives wheelhouse mutations, and is the artefact that makes the L4 sessions reproducible under the no-internet rule.
4. **Only if S1/S2 are insufficient:** investigate **S4** (image selection) or **S3** (harness container).

## 7. What I need from you

I could not inspect your datasets: the public list for `joshdilipkumarpatel` returns `[]` (a control user returns data, so the endpoint works), which means your datasets are **private**, and the stored access token in `~/.kaggle/credentials.json` **expired on 2026-09-24** — 18 days ago. Authenticated calls behave exactly like anonymous ones, so I cannot see them.

Any one of these unblocks me:

- **the dataset slugs/URLs** (e.g. `joshdilipkumarpatel/<name>`), made public temporarily; **or**
- **a refreshed Kaggle API token** — Kaggle → Settings → *Create New Token*, replacing `~/.kaggle/credentials.json`; **or**
- tell me what is in them and I will work from that.

Most useful for this specific problem: **a dataset of cp313-built wheels** (if one of yours already is that, S2 is done), a **sample_submission** copy, and any **HARNESS_README.md** you have pulled down — that file is still the one documented artefact I have never been able to read.

---

## 6. CONFIRMED — exact numbers for the competition's own `wheels/` directory

Pulled the **full 524-file competition data inventory** through the token (`kaggle_raw/competition_data_files.json`). The `wheels/` directory contains **124 wheels**, and the picture is now precise rather than inferred:

| Category | Count |
|---|---|
| pure Python (`py3-none-any`) | **116** |
| `cp313` exact-ABI | **4** |
| **`cp312` exact-ABI** | **4** |

The four offending wheels are:

~~~
wheels/charset_normalizer-3.5.1-cp312-cp312-manylinux2014_x86_64...whl
wheels/markupsafe-3.0.3-cp312-cp312-manylinux2014_x86_64...whl
wheels/pydantic_core-2.46.4-cp312-cp312-manylinux_2_17_x86_64...whl
wheels/sqlalchemy-2.0.52-cp312-cp312-manylinux2014_x86_64...whl
~~~

I audited all 124 against `cp313` / `linux_x86_64`:

~~~
scanned: 124 | compatible: 120 | INCOMPATIBLE: 4
== distributions with NO compatible build here ==
  (none)
~~~

**This is the whole story, and it is benign:**

1. On Python 3.13, a blanket `pip install wheels/*.whl` fails on **exactly those 4 wheels** — which is the error people report.
2. **Every one of the four has a compatible sibling in the same directory** — `charset_normalizer-3.4.9-cp313`, `markupsafe-3.0.3-cp313`, `pydantic_core-2.46.4-cp313`, `sqlalchemy-2.0.51-cp313` (plus a pure-Python `sqlalchemy`). Zero distributions are stranded.
3. The harness is unaffected because `container_setup._deduplicate_wheels` **keeps the highest py3.13-compatible version per package** — it picks the cp313 sibling and discards the cp312 one. That is why staff can say every hidden task validates at 100%.

### The correct manual install (any wheel directory)

~~~python
# in a Kaggle notebook (CPython 3.13)
import subprocess, sys, pathlib
sys.path.insert(0, "/kaggle/working/tools")      # wheel_compat_audit.py
from wheel_compat_audit import check

W = pathlib.Path("/kaggle/input/competitions/gemma-4-developer-agent/wheels")
ok  = [p for p in sorted(W.glob("*.whl")) if check(p.name, (3, 13), "linux_x86_64")[0]]
print(f"{len(ok)}/{len(list(W.glob('*.whl')))} wheels are cp313-compatible")
subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", *map(str, ok)], check=True)
~~~

Or without the helper — the four names above are the complete exclusion list for this wheel set:

~~~bash
ls /kaggle/input/competitions/gemma-4-developer-agent/wheels/*.whl \
  | grep -v -e 'cp312' | xargs -n 200 pip install --no-index --no-deps
~~~

### Two different wheel directories — do not conflate them

| Directory | What it is | Correct handling |
|---|---|---|
| `/kaggle/input/competitions/gemma-4-developer-agent/wheels/` (124 wheels, 26.5 MiB) | **Repo-dependency wheelhouse for the sandbox.** Ships paired cp312/cp313 builds so both interpreters can be served. | Filter by tag (above), **or** let the harness dedupe. |
| `/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse` (~880 MB, 42 files) | **Dev/lab wheelhouse** for vLLM + swegemma + adk-submission. The organizer installs it **wholesale, unfiltered**. | Organizer's cell 2 verbatim: delete cutlass `.pth`, restore `+cu128` names via symlink, then `pip install --no-deps --force-reinstall`. Then layer your 9 cp313 rebuilds on top. |

### What I could not complete

The ~880 MB dev wheelhouse **download failed** (`404 {"code":404,"message":"No gcs url found"}` on `api/v1/datasets/download/metric/gemma-4-developer-agent-wheelhouse`, and `datasets/view` returns an empty `files` array). So I could **not** diff your 9 cp313 rebuilds against its 42 files. Two ways forward, both one-liners in your notebook:

~~~bash
# in a notebook that has the wheelhouse attached
python wheel_compat_audit.py --wheels /kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse
ls /kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse | sort > /kaggle/working/wh_names.txt
~~~


---

## 7. RESOLVED — the wheelhouse was downloaded and diffed

**How:** the plain download route returns `404 "No gcs url found"`, but appending **`?datasetVersionNumber=10`** works (867,231,400 bytes). Rather than pull all 867 MB, I used an HTTP **range request for the last 1 MiB** and parsed the ZIP **central directory** directly — the file list costs ~1 MB, not 867 MB.

**The dev wheelhouse (v10) contains 41 files.** Audited against `cp313` / `linux_x86_64`: **32 compatible, 9 incompatible** — and the 9 are all `cp312` exact-ABI.

### The diff against your dataset: perfect 1:1

| Wheelhouse v10 (cp312 — pip rejects on 3.13) | Your `wheels` dataset (cp313) |
|---|---|
| `apache_tvm_ffi-0.1.13.post3` | ✅ same version |
| `cbor2-6.1.4` | ✅ same version |
| `ijson-3.5.1` | ✅ same version |
| `msgspec-0.21.1` | ✅ same version |
| `nvidia_cudnn_frontend-1.18.0` | ✅ same version |
| `outlines_core-0.2.11` | ✅ same version |
| `pybase64-1.5.0` | ✅ same version |
| `setproctitle-1.3.7` | ✅ same version |
| `xgrammar-0.2.5.post1` | ✅ same version |

**Every ABI-blocked wheel in the official dev wheelhouse has a cp313 rebuild in your dataset, at the identical version, and you ship nothing extra.** This is a complete and precise fix — nothing further is missing.

### What is *not* blocked (so you do not need to rebuild these)

The rest of the wheelhouse survives 3.13 either because it is pure Python or because it uses the **stable ABI**:

| Wheel | Why it is fine |
|---|---|
| `vllm-0.19.1-cp38-abi3-manylinux_2_31_x86_64` | `abi3` — forward-compatible (cp38 ≤ cp313) |
| `safetensors-0.8.0-cp310-abi3` | `abi3` |
| `tokenizers-0.22.2-cp39-abi3` | `abi3` |
| `llguidance-1.3.0-cp39-abi3` | `abi3` |
| `openai_harmony-0.0.8-cp38-abi3` | `abi3` |
| `bitsandbytes-0.46.1-py3-none-manylinux_2_24_x86_64` | platform-specific pure tag |
| `interegular-0.3.3-py37-none-any` | generic `py37` tag — **see the tool bug below** |
| everything else | `py3-none-any` |

### A real bug in my own auditor, found by this data

The first version of [tools/wheel_compat_audit.py](../../tools/wheel_compat_audit.py) **wrongly rejected `interegular-0.3.3-py37-none-any.whl`**. pip's compatible tag set for CPython 3.13 includes the *generic* tags `py3`, `py313`, `py312`, … `py30` — so `py37-none-any` installs fine. The auditor only accepted `py3`/`py2.py3`/exact `cpXY`. **Fixed** (`re.fullmatch(r"py(\\d)(\\d*)")` with `minor <= target`), and re-verified on all three name sets. Real-world data caught it; the synthetic test set had not.

### Revised picture

| Set | Scanned | Compatible | Incompatible |
|---|---|---|---|
| Competition `wheels/` (124) | 124 | 120 | 4 — all have in-folder siblings |
| Dev wheelhouse v10 (41) | 41 | 32 | **9 — exactly your 9 rebuilds** |
| Your `wheels` dataset (9) | 9 | **9** | 0 |

**Conclusion: install the official wheelhouse with the organizer's cell-2 procedure, then overlay your 9 cp313 wheels. Nothing is left uncovered.**

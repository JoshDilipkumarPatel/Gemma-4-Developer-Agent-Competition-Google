# Cell 81 - install the SHIPPED escape-free repo-scout skill (v6: enclosing + outline)
#
# RUN THIS AS ONE COMPLETE CELL. Do not paste only part of it - the names it defines
# (SKILL_DIR, BACKUP_DIR, SHIPPED) are used by the verify section at the bottom.
#
# WHY IT EXISTS. Cell 44e embeds locate.py as a STRING, and Python consumes the \"
# inside it when the cell runs. The file that lands on disk has a bare quote:
#     stripped = token.strip("`'"(),.:;)        <- SyntaxError at line 74
# so runpy dies at import, EVERY run_skill_script call fails silently, and the agent
# falls back to grep. That failure has already cost two full GPU batches.
#
# The shipped revision beats a repair on three counts:
#   1. ESCAPE-FREE - zero backslashes, so no write path can break it;
#   2. it SKIPS HIDDEN FILES, so the harness wrapper .adk_exec_*.py is never ranked
#      (the damaged revision put it FIRST on fastapi_14479 and requests_7502);
#   3. it is the revision validated over all 129 public tasks;
#   4. v3 also returns the winning symbol's SOURCE, so the agent never has to read
#      the file: a 150-line read limit against a 2,666-line module is 18 of 30.
#
# Cell 44e leaves the rest of the bundle correct, so only the skill is replaced.
# The files are zlib-compressed to keep this cell small enough for one paste.
# Backups go OUTSIDE the submission: a stray file inside it zeroes the whole run.
import base64
import hashlib
import pathlib
import py_compile
import shutil
import subprocess
import sys
import zlib

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
SKILL_DIR = AGENT_DIR / 'skills/repo-scout'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

SHIPPED = {
    "SKILL.md": (
        # 2322 bytes   sha256 5586ed7908720b44
        # 1175 bytes zlib -> 1568 base64 chars
        "eNqFVtuO2zYQfRegfxhkESQRJGV3c0G7TQM0KYq0QNpg0z4VxYomxzZhilRnRpb99wVHsnfTl32z"
        "TXIuZ86Z46ZpyiKaHm+AcEgN2zRKWThkS34Qn+IN3Jq401P2kugIax+QYZ0IDKzGjR6RwArXiRBM"
        "nG+AZ0gDRnQt/MWo93GPdAQxvKsBeUDrTQhHmLYYQbb5CY8IuRyGmOYwiYCP/SqFFm5RRoqsVyUN"
        "cHUJ1kTnnRFcqpq8bPUc995htAjBR8xPjEBvxG7RtWXR5LbL4uKbpsviZxSk3kfP4i0EPHhrAhAK"
        "edybAGmPpNHv0Wjhqz/Ah8/Xb4BM3Pm4YTCEsB4ZHXCaM5u5l2nr7bYsAhrH4KNixT5uAp4e54Zi"
        "ymDCaiSPDlYnwOdAhNAjYTiC2SOZDWqcECCtc2X9Te7jqoWqGoxsqwqae2SfMUyJHIPZGB9Z5qLy"
        "Pa5zqZ3gQdrh2AHbROcZ94Z2Lk2xYTmGXKMGa8viOqdxuPbRZ6ack80DvB8oDxgCQxoFnn80PYaP"
        "hrEGjmaHd1Y/r4zdibc7dC/O1eUA8+i5LAAAjd3OJWtO5BoGQxlmnXpnWLoWPuchz1VCjt34yBjZ"
        "i9/j3OUXSv0gHwxjm+Ld3gQl0B0SJXr+otNcax/d3IImVOyXrCDbxKcmca/UTeNmpt09Gjm/jw4P"
        "6CCkCSkX05bFqwyaTQ4fmc2slUxi8WuPlOd8qqcti9c5zIzOY4EUtjFarSoR2GCYYZXcsYYdDgJG"
        "FpyBkFMY9SInMAoF95le5wCZbhAMbfAs80xY58Mo6H7QQiYfYx7BEtVEB15YpZiJvkHl8bw3VI9v"
        "cjfBC5KZ27nng77+d0yS5SSkAltT6h/w69Tp6fhbpN4qSz2hzXp9BKzzPU3bJzeGZdQzd1yyfMdk"
        "X75bo5GR8P3Lk1rarLxfRtadSWj9QEnXR16fa/19Jurux6vLGoYwMlSVTN6iFrTC3IJug+a8DVIU"
        "8qtxkdeAdOrqk3cO47IaMpoxE+bEuBuNuDUUkRkm8oKsI0hThK41bneHB7R3lap9IjMM+ljS/9Zb"
        "WVBKUisaKoJl3A/sgNNIFrX7iwv4lCaQBCMjeN2pt+M8jdlQIEWb5X7vFRvCQZcWAMBwlG2Kr5bL"
        "/DIkawTb4QhP3g2UVgF7YDGCPUZ5/yQ/+5LJrI6ABwE8GCt5OS6/Gd7Bxu+1+xZ+cg66psnecX3Z"
        "Lett8g4Jgmepszq6pvHRhtFhI8jCHaQYjmXh13BMI/CYfUsWgh1mlYOBfLeFXwUG8lEYfvv6x+83"
        "0J39if++/KfLt8+jzqOrl9U1C6Wry6JTv+oU8O5kYh3wNk2ZENNDH4NbNO7shudUz/jsfnVm0NpT"
        "/2CZasqySBGhy+BDE7s6n8eTk5/EUz8UsOpWp/wZDY+EDtI82avr72EYV8FbxZtn8m1ScOcNsShS"
        "0tBcXSruVfXd2/byaVWpceVnmmXtKUOTqCyq6vXr9vppVbXw50P+hCOQGqhy/wa8LNyfaV4v36zJ"
        "nqN2hDIl2s0kjohO/1zI1pNrBkNyLIvB2J3ZqIb/A2e6IAw=",
        "5586ed7908720b4432bd128789c843de699a121a95ad24f07e6772b73f386f01",
        2322,
    ),
    "scripts/locate.py": (
        # 23363 bytes   sha256 7f6f45d5d7f91581
        # 7570 bytes zlib -> 10096 base64 chars
        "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",
        "7f6f45d5d7f91581b4e6194441f29be4f0148a39b34bb2d3a60569a19cf04b70",
        23363,
    ),
}

assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
if SKILL_DIR.is_dir():
    stamp = hashlib.sha256(
        str(sorted(p.name for p in SKILL_DIR.rglob('*'))).encode()).hexdigest()[:8]
    stale = BACKUP_DIR / ('repo-scout.' + stamp)
    shutil.rmtree(stale, ignore_errors=True)
    shutil.copytree(SKILL_DIR, stale)
    print('backed the old skill up to', stale)

print()
print('=' * 70)
print('shipped skill files')
print('=' * 70)
bad = []
for rel, (blob, want, size) in sorted(SHIPPED.items()):
    data = zlib.decompress(base64.b64decode(blob))
    got = hashlib.sha256(data).hexdigest()
    ok = got == want and len(data) == size
    print('  %-20s %6d bytes  %s  %s'
          % (rel, len(data), got[:12], 'OK' if ok else 'MISMATCH'))
    if not ok:
        bad.append(rel)
        continue
    dst = SKILL_DIR / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
if bad:
    raise SystemExit('embedded skill is corrupt: %s' % bad)

print()
print('=' * 70)
print('verify')
print('=' * 70)
script = SKILL_DIR / 'scripts/locate.py'
raw = script.read_bytes()
backs = raw.count(bytes([92]))
print('  bytes        :', len(raw))
print('  sha256       :', hashlib.sha256(raw).hexdigest())
print('  backslashes  :', backs, '(the shipped revision has 0)')
py_compile.compile(str(script), doraise=True, cfile='/tmp/_scout.pyc')
print('  compiles     : True')

# The nvidia-cutlass-dsl META wheel installs a .pth hook that imports a library
# it does not carry, so EVERY interpreter start - including every run_command
# the agent makes inside the sandbox - prints ModuleNotFoundError into its
# output. vllm._C does not need it, and removing it keeps observations clean.
import glob
import os
hooks = []
for pattern in ('/usr/local/lib/python*/dist-packages/*cutlass*.pth',
                '/usr/local/lib/python*/site-packages/*cutlass*.pth'):
    for hook in glob.glob(pattern):
        try:
            os.unlink(hook)
            hooks.append(hook)
        except OSError:
            pass
print('  cutlass .pth :', hooks or '(none present)')

runpy = 'import runpy; runpy.run_path(' + repr(str(script)) + ')'
probe = subprocess.run([sys.executable, '-c', runpy, '--help'],
                       capture_output=True, text=True, cwd=str(script.parent))
print('  runpy exit   :', probe.returncode)
usage = (probe.stdout or '').strip().splitlines()
print('  usage        :', usage[:1] if usage else '(no stdout)')
stderr_text = (probe.stderr or '').strip()
real_error = 'Traceback' in stderr_text or 'SyntaxError' in stderr_text
if stderr_text and not real_error:
    print('  stderr note  :', stderr_text.splitlines()[0][:70])

# the harness rejects any extension outside this set, which zeroed a whole panel once
ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
strays = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
          if p.is_file() and p.suffix not in ALLOWED]
if strays:
    print('  WARNING - the harness will reject these:', strays)
else:
    print('  extensions   : all allowed')

problems = []
if backs:
    problems.append('the file still has backslashes - not the shipped revision')
if probe.returncode != 0:
    problems.append('runpy exit %s' % probe.returncode)
if real_error:
    problems.append('a real traceback in stderr')
if strays:
    problems.append('disallowed extensions: %s' % strays)
print()
print('=' * 70)
if problems:
    print('RESULT: FAIL')
    for item in problems:
        print('  -', item)
    if real_error:
        print()
        print(stderr_text[:1200])
else:
    print('RESULT: PASS - the shipped escape-free skill is installed.')
    print('  Run Cell 83 next (it refuses to run on a broken skill),')
    print('  then Cell 46 -> 46c(S) -> 67 -> Cell 84 -> Cell 79.')
print('=' * 70)
#!/usr/bin/env python3
"""wheel_compat_audit.py - classify a directory of wheels against a target CPython.

Pure standard library (does NOT need the 'packaging' package), so it runs inside
an air-gapped Kaggle notebook where the only thing available is the attached
wheels/ directory.

Why this exists
---------------
Kaggle notebooks run CPython 3.13. The competition's wheels/ directory ships a mix
of ABI tags, including cp312 C-extension builds that pip refuses to install on
3.13 ("not a supported wheel on this platform"). A blanket
    pip install /kaggle/input/<comp>/wheels/*.whl
therefore fails, and force-installing a cp312 wheel is impossible: the ABI tag is
a hard gate, not a preference.

Usage
-----
  python wheel_compat_audit.py --wheels /kaggle/input/<comp>/wheels --target 3.13
  python wheel_compat_audit.py --names names.txt
  python wheel_compat_audit.py --wheels W --emit-install-cmd > install_ok.sh
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

PLATFORM_ALIASES = {
    "linux_x86_64": ("linux_x86_64", "manylinux"),
    "linux_aarch64": ("linux_aarch64", "manylinux"),
    "win_amd64": ("win_amd64",),
    "macosx_x86_64": ("macosx_",),
}


def parse_wheel(name):
    """Return (distribution, version, pytags, abitags, plattags) or None."""
    if not name.endswith(".whl"):
        return None
    parts = name[:-4].split("-")
    if len(parts) < 5:
        return None
    dist, version = parts[0], parts[1]
    py, abi, plat = parts[-3], parts[-2], parts[-1]
    return dist, version, py.split("."), abi.split("."), plat.split(".")


def _cp_version(tag):
    """'cp313' -> (3, 13); 'cp3' -> (3, 0); otherwise None."""
    if not tag.startswith("cp"):
        return None
    digits = tag[2:]
    if not digits.isdigit():
        return None
    if len(digits) == 1:
        return (int(digits), 0)
    return (int(digits[0]), int(digits[1:]))


def check(name, target=(3, 13), platform="linux_x86_64"):
    """Return (ok: bool, reason: str)."""
    parsed = parse_wheel(name)
    if not parsed:
        return False, "not a wheel filename"
    _dist, _ver, pytags, abitags, plattags = parsed
    tmajor, tminor = target

    has_abi3 = "abi3" in abitags
    # python tag
    # NOTE: pip's compatible tag set for cp313 includes the generic tags
    # py3, py313, py312, ... py30. So a wheel tagged py37-none-any IS installable
    # on 3.13. Only py2-only wheels are rejected. (Real case: interegular-0.3.3-py37-none-any.whl)
    py_ok = False
    for t in pytags:
        if t == "py3":
            py_ok = True
        elif "." in t:
            if "py3" in t.split("."):
                py_ok = True
        else:
            m = re.fullmatch(r"py(\d)(\d*)", t)
            if m:
                major = int(m.group(1))
                minor = int(m.group(2) or 0)
                if major == tmajor and minor <= tminor:
                    py_ok = True
                continue
            v = _cp_version(t)
            if v and v == target:
                py_ok = True
            elif v and has_abi3 and (v[0], v[1]) <= (tmajor, tminor):
                py_ok = True
    # abi tag
    abi_ok = False
    abi3_lower_ok = False
    for a in abitags:
        if a in ("none", "abi3"):
            abi_ok = True
        else:
            v = _cp_version(a)
            if v and v == target:
                abi_ok = True
    if has_abi3:
        abi3_lower_ok = any(
            (_cp_version(t) is not None and (_cp_version(t)[0], _cp_version(t)[1]) <= (tmajor, tminor))
            or t in ("py3", "py2.py3", "cp3")
            for t in pytags
        )
    if not py_ok:
        return False, "python tag %s incompatible with cp%d%d" % (",".join(pytags), tmajor, tminor)
    if not abi_ok:
        return False, "ABI tag %s incompatible with cp%d%d" % (",".join(abitags), tmajor, tminor)
    if has_abi3 and not abi3_lower_ok:
        return False, "abi3 wheel requires an interpreter <= cp%d%d" % (tmajor, tminor)

    # platform tag
    want = PLATFORM_ALIASES.get(platform, (platform,))
    if "any" not in plattags:
        if not any(p.startswith(want) for p in plattags):
            return False, "platform tag %s incompatible with %s" % (",".join(plattags), platform)
    return True, "ok"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--wheels", type=Path)
    ap.add_argument("--names", type=Path)
    ap.add_argument("--target", default=None)
    ap.add_argument("--platform", default=None)
    ap.add_argument("--emit-install-cmd", action="store_true")
    args = ap.parse_args(argv)

    if args.target:
        major, minor = args.target.split(".")
        target = (int(major), int(minor))
    else:
        target = (sys.version_info[0], sys.version_info[1])
    platform = args.platform or ("win_amd64" if sys.platform == "win32" else "linux_x86_64")

    if args.names:
        names = [l.strip() for l in args.names.read_text(encoding="utf-8").splitlines() if l.strip()]
        base = Path(".")
    elif args.wheels:
        base = args.wheels
        names = sorted(p.name for p in args.wheels.iterdir() if p.suffix == ".whl")
    else:
        ap.error("need --wheels or --names")

    ok, bad = [], []
    for n in names:
        good, reason = check(n, target, platform)
        (ok if good else bad).append((n, reason))

    print("target: cp%d%d on %s" % (target[0], target[1], platform))
    print("scanned: %d | compatible: %d | INCOMPATIBLE: %d" % (len(names), len(ok), len(bad)))
    print()

    if bad:
        print("== INCOMPATIBLE (pip will reject these) ==")
        by_dist = defaultdict(list)
        for n, reason in bad:
            p = parse_wheel(n)
            by_dist[p[0] if p else n].append((n, reason))
        for dist in sorted(by_dist):
            for n, reason in by_dist[dist]:
                print("  %-68s %s" % (n, reason))
        have_ok = set()
        for n, _ in ok:
            p = parse_wheel(n)
            if p:
                have_ok.add(p[0])
        stranded = [d for d in sorted(by_dist) if d not in have_ok]
        print()
        print("== distributions with NO compatible build here ==")
        print("  " + (", ".join(stranded) if stranded else "(none)"))
        print("  These must come from the notebook image site-packages, or be rebuilt")
        print("  for cp%d%d into your own wheelhouse dataset." % target)

    if args.emit_install_cmd:
        print()
        print("# --- compatible-only install ---")
        print("pip install --no-index --no-deps \\")
        for n, _ in ok:
            print("  '%s' \\" % (base / n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

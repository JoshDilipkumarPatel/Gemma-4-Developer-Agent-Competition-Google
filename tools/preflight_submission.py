#!/usr/bin/env python3
"""Preflight + package a Gemma-4 developer-agent submission bundle.

Mirrors the harness contract: allowed extensions, 3 GiB unpacked cap, agent.yaml at the
archive root, no bytecode, and the eval_config envelope the rules define.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import sys
import zipfile

ALLOWED = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
CAP_BYTES = 3 * 1024**3
MODEL = "gemma-4-31b-it-qat-w4a16-ct"
SHIPPED = {"timeout_seconds": 300, "max_tool_calls": 30, "max_time_minutes": 4.5, "max_turns": 60}
TASKS, RESERVE, WALL = 120, 60, 720


def validate(root: pathlib.Path) -> list[str]:
    errs: list[str] = []
    if not (root / "agent.yaml").is_file():
        errs.append("no agent.yaml at the bundle root")
        return errs

    files = [p for p in sorted(root.rglob("*")) if p.is_file()]
    for p in files:
        rel = p.relative_to(root).as_posix()
        if p.suffix not in ALLOWED:
            errs.append(f"disallowed extension: {rel}")
        if "__pycache__" in p.parts or p.suffix == ".pyc":
            errs.append(f"bytecode must not ship: {rel}")
        if p.stat().st_size == 0:
            errs.append(f"empty file: {rel}")
    total = sum(p.stat().st_size for p in files)
    if total > CAP_BYTES:
        errs.append(f"unpacked size {total} exceeds the {CAP_BYTES} cap")

    agent = (root / "agent.yaml").read_text(encoding="utf-8")
    if "SequentialAgent" not in agent and "LlmAgent" not in agent:
        errs.append("agent.yaml declares neither SequentialAgent nor LlmAgent")
    # layout-agnostic: the model must be pinned somewhere in the bundle's YAML
    yaml_text = "\n".join(p.read_text(encoding="utf-8", errors="ignore")
                          for p in sorted(root.rglob("*.y*ml")))
    if MODEL not in yaml_text:
        errs.append(f"no YAML in the bundle pins {MODEL}")

    ev_path = root / "eval_config.yaml"
    if not ev_path.is_file():
        errs.append("no eval_config.yaml")
    else:
        ev = dict(re.findall(r"^\s+(\w+):\s*([0-9.]+)\s*$", ev_path.read_text(encoding="utf-8"), re.M))
        ev = {k: float(v) for k, v in ev.items()}
        for k, v in SHIPPED.items():
            if k in ev and ev[k] != v:
                errs.append(f"eval_config {k}={ev[k]} != shipped {v}")
        if not (30 <= ev.get("timeout_seconds", 0) <= 300):
            errs.append("timeout_seconds outside 30..300")
        if not (1 <= ev.get("max_tool_calls", 0) <= 200):
            errs.append("max_tool_calls outside 1..200")
        if not (1 <= ev.get("max_turns", 0) <= 500):
            errs.append("max_turns outside 1..500")
        if TASKS * ev.get("max_time_minutes", 0) + RESERVE > WALL:
            errs.append("120 x max_time_minutes + 60 reserve exceeds the 720 min wall clock")

    # every tool named in a prompt must be declared for that agent
    declared_all: set[str] = set()
    for sub in (root / "sub_agents").glob("*.yaml"):
        txt = sub.read_text(encoding="utf-8")
        m = re.search(r"^tools:\s*\n((?:\s+-\s*\S+\n?)+)", txt, re.M)
        dec = set(re.findall(r"-\s*(\S+)", m.group(1))) if m else set()
        declared_all |= dec
        rel = re.search(r"^instruction:\s*!include\s+(\S+)", txt, re.M)
        if rel:
            pp = (sub.parent / rel.group(1)).resolve()
            if pp.exists():
                body = pp.read_text(encoding="utf-8")
                for t in re.findall(r"\b(run_command|submit_patch|get_status|read_file|edit_file|write_file|get_code_neighbors|search_similar_code|get_code_subgraph|run_skill_script)\b", body):
                    if t not in dec:
                        errs.append(f"{sub.name}: prompt references undeclared tool {t}")

    # orphaned prompts
    referenced = set()
    # the ROOT agent.yaml counts too - the official layout puts !include there
    roots = [p for p in root.glob("agent.y*ml")] + sorted((root / "sub_agents").glob("*.yaml"))
    for cfg in roots:
        for m in re.finditer(r"^\s*instruction:\s*!include\s+(\S+)",
                             cfg.read_text(encoding="utf-8"), re.M):
            referenced.add(pathlib.PurePosixPath(m.group(1)).name)
    for p in (root / "prompts").glob("*.md"):
        if p.name not in referenced:
            errs.append(f"orphaned prompt (never included): prompts/{p.name}")
    return errs


def package(root: pathlib.Path, dest: pathlib.Path) -> pathlib.Path:
    """Deterministic zip: sorted entries, fixed timestamps, stable permissions.

    Zip stores mtimes, so a naive build produces a different sha256 on every run and
    "zip == folder" can never be asserted. Pinning the timestamp makes the archive a
    reproducible identity.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    stamp = (1980, 1, 1, 0, 0, 0)
    names = sorted(
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=stamp)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (root / name).read_bytes())
    return dest


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "submission/current")
    dest = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "dist/submission.zip")
    problems = validate(root)
    print(f"bundle: {root}")
    files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    for f in files:
        print(f"   {(root / f).stat().st_size:>7}  {f}")
    total = sum((root / f).stat().st_size for f in files)
    print(f"\n{len(files)} files, {total:,} bytes unpacked")
    if problems:
        print("\nVALIDATION PROBLEMS:")
        for e in problems:
            print("   -", e)
    else:
        print("\nvalidation: clean")
    out = package(root, dest)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"\nwrote {out}  ({out.stat().st_size:,} bytes)")
    print("sha256:", digest)
    with zipfile.ZipFile(out) as z:
        print("archive root:", "]"[0] if False else z.namelist()[0], "| entries:", len(z.namelist()))

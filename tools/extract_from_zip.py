#!/usr/bin/env python3
"""extract_from_zip.py - pull selected members out of the 20 GiB competition zip.

Reads only what you ask for; the zip stays on disk. Also prints the manifest
summary and the task -> graph filename mapping.

Edit ZIP / WANT below, or import and call extract().
"""
import os, zipfile, pathlib, json, collections, random
Z = os.environ.get("COMPETITION_ZIP", "data/gemma-4-developer-agent.zip")
zf = zipfile.ZipFile(Z)
names = zf.namelist()
def show(prefix, n=6):
    sub = [x for x in names if x.startswith(prefix)]
    print(f"\n{prefix}  ({len(sub)} entries)")
    for x in sub[:n]: print("   ", x)
    return sub
g = show("graphs/"); e = show("embeddings/"); w = show("wheels/", 4); s = show("snapshots/", 4)
show("docker/"); show("sandbox/"); show("sample_submission/", 4); show("tasks", 2)
# naming pattern
pat = collections.Counter()
for x in g:
    base = pathlib.Path(x).stem
    parts = base.rsplit("_", 1)
    pat[len(parts[-1]) if len(parts) > 1 else -1] += 1
print("\ngraph filename: suffix-length histogram (40 = commit sha):", dict(pat))
out = pathlib.Path("data/competition")
out.mkdir(parents=True, exist_ok=True)
want = ["tasks.jsonl", "HARNESS_README.md"]
want += [x for x in names if x.startswith("docker/") or x.startswith("sandbox/")]
random.seed(7)
sample_g = sorted(g)[:3]
sample_e = [x for x in sorted(e) if pathlib.Path(x).stem in {pathlib.Path(y).stem for y in sample_g}][:3]
want += sample_g + sample_e
for x in want:
    if x.endswith("/"): continue
    dest = out / x
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(x) as src, open(dest, "wb") as dst:
        dst.write(src.read())
    print(f"extracted {x} -> {dest.stat().st_size} B")
print("\nSTILL IN ZIP (not extracted):", sum(1 for x in names if not (out / x).exists()), "entries")


#!/usr/bin/env python3
"""verify_dataset.py - check the competition dataset against the claims in docs/.

Verifies, from the real files:
  1. every task in tasks.jsonl maps to a commit-named graph + embedding
  2. graph structure: edge vocabulary and node kinds (incl. async)
  3. embedding geometry: random-pair cosine, distinct vectors, norms

Run after extracting tasks.jsonl, a few graphs and a few embeddings
(see tools/extract_from_zip.py and data/competition/README.md).
"""
import json, pathlib, zlib, collections, random, numpy as np
root = pathlib.Path("data/competition")
manifest = json.loads((root/"_zip-manifest.json").read_text(encoding="utf-8"))
have = {f["name"] for f in manifest}

tasks = [json.loads(l) for l in (root/"tasks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print("=== tasks.jsonl ===")
print("tasks:", len(tasks))
print("fields:", sorted(tasks[0].keys()))
repo_short = lambda r: r.split("/")[-1]
misses = []
for t in tasks:
    gname = f"graphs/{repo_short(t['repo'])}_{t['base_commit']}.json"
    if gname not in have: misses.append((t["instance_id"], gname))
print("tasks with a matching commit-named graph in the zip:", len(tasks)-len(misses), "/", len(tasks))
if misses: print("  MISSING:", misses[:5])
print("repo distribution:", dict(collections.Counter(t["repo"] for t in tasks)))
print("gold patch present:", sum(1 for t in tasks if t.get("patch")), "| test_patch present:", sum(1 for t in tasks if t.get("test_patch")))
print("hints_text non-empty:", sum(1 for t in tasks if (t.get("hints_text") or "").strip()))

# graph structure
gp = sorted((root/"graphs").glob("*.json"))[0]
G = json.loads(gp.read_text(encoding="utf-8"))
print(f"\n=== graph {gp.name} ===")
print("directed:", G.get("directed"), "| multigraph:", G.get("multigraph"), "| nodes:", len(G["nodes"]), "| edges:", len(G["edges"]))
print("edge types:", dict(collections.Counter(e["type"] for e in G["edges"])))
txt = [n["text"] for n in G["nodes"] if n.get("text")]
async_n = sum(1 for t in txt if t.lstrip().startswith("async ") or " async def " in t or t.lstrip().startswith("async\n"))
print("nodes:", len(G["nodes"]), "| node keys:", sorted(G["nodes"][0].keys()))
print("nodes whose text contains 'async def':", sum(1 for t in txt if "async def" in t))
print("sample node id:", G["nodes"][0]["id"])

# embeddings
ep = sorted((root/"embeddings").glob("*.npz"))[0]
z = np.load(ep, allow_pickle=False)
keys = list(z.keys())
print(f"\n=== embeddings {ep.name} ===")
print("arrays:", len(keys), "| sample key:", keys[0], "| shape:", z[keys[0]].shape, "| dtype:", z[keys[0]].dtype)
M = np.stack([z[k] for k in keys])
n = M.shape[0]
idx = np.random.RandomState(0).randint(0, n, size=(4000, 2))
cos = np.sum(M[idx[:,0]]*M[idx[:,1]], axis=1)/(np.linalg.norm(M[idx[:,0]],axis=1)*np.linalg.norm(M[idx[:,1]],axis=1))
print(f"vectors: {n} | mean random-pair cosine: {cos.mean():.3f} | median {np.median(cos):.3f} | frac >= 0.99: {(cos>=0.99).mean()*100:.1f}%")
uq = np.unique(np.round(M, 6), axis=0)
print(f"distinct vectors (rounded 1e-6): {len(uq)} / {n}")
norms = np.linalg.norm(M, axis=1)
print(f"norm: mean {norms.mean():.3f} std {norms.std():.3f} min {norms.min():.3f} max {norms.max():.3f}")


# ---- async node census (folded in from the one-off check) ----
import json, pathlib, collections
root = pathlib.Path("data/competition")
G = json.loads(sorted((root/"graphs").glob("*.json"))[0].read_text(encoding="utf-8"))
def head(t):
    for line in t.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith('"""') or line.startswith("'''"): continue
        return line
    return ""
kinds = collections.Counter()
async_nodes = []
for n in G["nodes"]:
    h = head(n.get("text",""))
    if h.startswith("async def"):
        kinds["async function"] += 1; async_nodes.append(n["id"])
    elif h.startswith("def"):
        kinds["sync function"] += 1
    elif h.startswith("class"):
        kinds["class"] += 1
    else:
        kinds["other"] += 1
print("node kinds in fastapi graph:", dict(kinds))
print("async function nodes (text begins 'async def'):", len(async_nodes))
print("examples:", async_nodes[:6])
# how many async nodes are reachable as call targets?
tgt = collections.Counter(e["target"] for e in G["edges"])
print("async nodes that are edge targets:", sum(1 for a in async_nodes if a in tgt))
print("async nodes that are edge sources:", sum(1 for a in async_nodes if any(e['source']==a for e in G['edges'])))


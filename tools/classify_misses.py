
import json, pathlib, re, collections
recs=[json.loads(l) for l in pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
misses=[r for r in recs if not r["gold_in_list"]]
print("Do candidates carry FULL paths or basenames?")
print("  sample candidates:", recs[0]["candidates"][:4])
print()
same_base=[]; wrong_file=[]
for r in misses:
    g=r["gold"][0]; gb=pathlib.Path(g).name
    cand_bases=[pathlib.Path(c).name for c in r["candidates"]]
    if gb in cand_bases:
        which=[c for c in r["candidates"] if pathlib.Path(c).name==gb]
        same_base.append((r,g,which))
    else:
        wrong_file.append((r,g))
print(f"MISS TYPE 1 - right basename present, wrong instance: {len(same_base)}")
for r,g,which in same_base:
    print(f"   {r['instance_id']:16} gold={g}")
    print(f"        candidate with same name: {which}")
print(f"\nMISS TYPE 2 - basename not present at all: {len(wrong_file)}")
for r,g in wrong_file:
    print(f"   {r['instance_id']:16} gold={g:46} top3={[pathlib.Path(c).name for c in r['candidates'][:3]]}")

# how much of the corpus shares a basename with the gold (ambiguity pressure)?
allb=collections.Counter()
for r in recs:
    for c in r["candidates"]: allb[pathlib.Path(c).name]+=1
print("\nMost repeated candidate basenames across all 129 tasks (ambiguity pressure):")
for b,n in allb.most_common(12): print(f"   {b:34} appears {n}x")

# signal check: does the issue contain any identifier that appears in the gold path?
print("\n--- identifier signal in the issue ---")
def toks(s): return set(t.lower() for t in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", s))
for name,grp in (("misses",misses),("hits",[r for r in recs if r["gold_in_list"]])):
    withsig=0
    for r in grp:
        it=toks(r["issue"]); gt=toks(r["gold"][0].replace("/"," ").replace("_"," ").replace(".py",""))
        if it & gt: withsig+=1
    print(f"  {name}: {withsig}/{len(grp)} issues share a token with the gold PATH ({100*withsig/len(grp):.1f}%)")

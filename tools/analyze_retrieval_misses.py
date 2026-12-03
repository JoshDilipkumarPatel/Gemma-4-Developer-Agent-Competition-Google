
import json, pathlib, re, collections
recs = [json.loads(l) for l in pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
misses = [r for r in recs if not r["gold_in_list"]]
hits   = [r for r in recs if r["gold_in_list"]]
print(f"MISSES: {len(misses)}/129   HITS: {len(hits)}/129")

def cat(fp):
    if fp.startswith("docs_src/"): return "docs_src (tutorial code)"
    if fp.startswith("docs/") or fp.endswith(".md") or fp.endswith(".rst"): return "documentation"
    if "/tests/" in fp or fp.startswith("tests/") or pathlib.Path(fp).name.startswith("test_"): return "test file"
    if fp.endswith(".py"): return "library source"
    return "other (" + pathlib.Path(fp).suffix + ")"

print("\n--- gold-file category, MISSES vs HITS ---")
mc = collections.Counter(cat(r["gold"][0]) for r in misses)
hc = collections.Counter(cat(r["gold"][0]) for r in hits)
for k in sorted(set(mc) | set(hc)):
    print(f"  {k:24} miss {mc.get(k,0):3}  hit {hc.get(k,0):3}   miss-rate {(mc.get(k,0)/(mc.get(k,0)+hc.get(k,0))*100):5.1f}%")

print("\n--- misses per repo ---")
print(" ", dict(collections.Counter(r["repo"] for r in misses)))
print("  hits per repo  :", dict(collections.Counter(r["repo"] for r in hits)))
print("  repo miss-rate :", {k: f"{sum(1 for r in misses if r['repo']==k)}/{sum(1 for r in recs if r['repo']==k)}" for k in sorted({r['repo'] for r in recs})})

print("\n--- the 22 misses in full ---")
for r in misses:
    g = r["gold"][0]
    print(f"\n  {r['instance_id']:18} {r['repo']:20} gold={g}")
    print("      issue (%d chars): %s" % (len(r["issue"]), r["issue"][:150].replace(chr(10)," ").encode("ascii","replace").decode()))
    print(f"      candidates: {', '.join(pathlib.Path(c).name for c in r['candidates'][:6])} ...")
    # is the gold file's directory represented among candidates?
    gd = str(pathlib.Path(g).parent)
    dirs = {str(pathlib.Path(c).parent) for c in r["candidates"]}
    print(f"      gold dir '{gd}' present in candidate dirs? {gd in dirs}")

print("\n--- issue length / identifier signals ---")
ident = re.compile(r"[A-Za-z_][A-Za-z0-9_.]{3,}")
for name, grp in (("miss", misses), ("hit", hits)):
    lens = [len(r["issue"]) for r in grp]
    ids = [len(set(ident.findall(r["issue"]))) for r in grp]
    print(f"  {name}: issue len median {int(sorted(lens)[len(lens)//2])}, identifiers median {int(sorted(ids)[len(ids)//2])}")

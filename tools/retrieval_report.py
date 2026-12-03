
import json, pathlib, collections
res=[json.loads(l) for l in pathlib.Path("data/retrieval_all129.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
rer={json.loads(l)["instance_id"]:json.loads(l) for l in pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
N=len(res)
print("tasks:",N)
def recall(key,k): return sum(1 for r in res if r[key]!=-1 and r[key]<=k)
print()
print("CONTENT BM25 (this experiment) - the file is the SOURCE, index built from snapshot contents")
for k in (1,3,5,10,20,50):
    c=recall("rank_content",k); h=recall("rank_hybrid",k)
    print(f"  recall@{k:<3} content {c:3}/{N} = {100*c/N:5.1f}%   hybrid(+path bonus) {h:3}/{N} = {100*h/N:5.1f}%")
print()
print("YOUR RETRIEVER (gamma4-reranker-data): recall@10 = %d/%d = %.1f%%" % (sum(1 for r in rer.values() if r["gold_in_list"]),N,100*sum(1 for r in rer.values() if r["gold_in_list"])/N))
print()
miss=[r for r in res if r["was_miss"]]; hit=[r for r in res if not r["was_miss"]]
print("ON YOUR 22 MISSES, does content retrieval recover them?")
for k in (1,5,10,50):
    c=sum(1 for r in miss if r["rank_content"]!=-1 and r["rank_content"]<=k)
    print(f"  recovered @{k:<3}: {c:2}/{len(miss)}")
print()
print("ON YOUR 107 HITS, does content retrieval also find them?")
for k in (1,10):
    c=sum(1 for r in hit if r["rank_content"]!=-1 and r["rank_content"]<=k)
    print(f"  also found @{k:<3}: {c:3}/{len(hit)} = {100*c/len(hit):.1f}%")
print()
print("=== HARD CEILING ANALYSIS ===")
noover=[r for r in res if r["gold_query_overlap"]==0]
absent=[r for r in res if r["gold_query_overlap"]==-1]
print("gold file shares ZERO query terms (lexical cannot reach it):", len(noover), "/", N)
for r in noover[:12]: print("   ", r["instance_id"], "->", r["gold"])
print("gold file NOT PRESENT in the snapshot at all (created BY the fix):", len(absent), "/", N)
for r in absent[:12]: print("   ", r["instance_id"], "->", r["gold"])
low=[r for r in res if 0 < r["gold_query_overlap"] <= 2]
print("gold file shares only 1-2 query terms:", len(low), "/", N)

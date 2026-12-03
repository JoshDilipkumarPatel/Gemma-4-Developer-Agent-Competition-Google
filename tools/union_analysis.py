
import json, pathlib
res={json.loads(l)["instance_id"]:json.loads(l) for l in pathlib.Path("data/retrieval_all129.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
rer={json.loads(l)["instance_id"]:json.loads(l) for l in pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
N=len(res)
print("=== UNION COVERAGE: your 10 candidates OR content-BM25 top-N ===")
print("(a perfect reranker over the union would keep the gold; recall here = coverage)")
for k in (10,20,50):
    cov=0
    for i,r in res.items():
        mine = r["rank_content"]!=-1 and r["rank_content"]<=k
        theirs = rer[i]["gold_in_list"]
        if mine or theirs: cov+=1
    print(f"  union(10 yours + {k:2} content) = {cov:3}/{N} = {100*cov/N:5.1f}%   (yours alone 82.9%, content alone {100*sum(1 for x in res.values() if x['rank_content']!=-1 and x['rank_content']<=k)/N:.1f}%)")
print()
print("=== HARD CEILING for any LEXICAL retriever ===")
absent=[i for i,r in res.items() if r["gold_query_overlap"]==-1]
zero=[i for i,r in res.items() if r["gold_query_overlap"]==0]
print(f"  gold file created by the fix (absent at base_commit): {len(absent)}")
print(f"  gold file shares zero query terms:                    {len(zero)}")
print(f"  => lexical ceiling approx {(N-len(absent)-len(zero))}/{N} = {100*(N-len(absent)-len(zero))/N:.1f}%")
print()
print("=== of the 9 'file created by the fix', is a SIBLING directory inferable? ===")
import re
for i in absent:
    g=res[i]["gold"]
    d=pathlib.Path(g).parent
    # is any part of the dir name a query token?
    qt=set(re.findall(r"[a-z]+", re.sub(r"https?://\\S+"," ",  " ".join(rer[i]["issue"].lower().split()))))
    dirparts=set(re.findall(r"[a-z]+", str(d).lower()))
    hit=sorted(qt & dirparts)
    print(f"  {i:16} {g:56} dir-token overlap: {hit if hit else 'NONE'}")


import json, pathlib, re, math, collections
p = pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl")
recs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
print("records:", len(recs))

# --- how the fields are used -------------------------------------------------
# answer = the file the system picked ("NONE" when it declined); gold = list of gold files
norm = lambda s: s.strip()
in_list = [r for r in recs if r["gold_in_list"]]
out_list = [r for r in recs if not r["gold_in_list"]]
print(f"gold_in_list True : {len(in_list)}")
print(f"gold_in_list False: {len(out_list)}")
print("of the False group, how many answered NONE:", sum(1 for r in out_list if r["answer"] == "NONE"), "/", len(out_list))
print("of the True  group, how many answered NONE:", sum(1 for r in in_list if r["answer"] == "NONE"), "/", len(in_list))

def correct(r):
    return r["answer"] in r["gold"]
acc = sum(1 for r in recs if correct(r))
print(f"\nEND-TO-END PICK ACCURACY: {acc}/{len(recs)} = {100*acc/len(recs):.1f}%")
acc_in = sum(1 for r in in_list if correct(r))
print(f"  picker accuracy GIVEN gold in list: {acc_in}/{len(in_list)} = {100*acc_in/len(in_list):.1f}%")
print(f"  retrieval ceiling (recall@10):      {len(in_list)}/{len(recs)} = {100*len(in_list)/len(recs):.1f}%")

# --- baseline: BM25 of issue text against candidate PATH tokens --------------
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
def path_tokens(fp):
    out = []
    for part in re.split(r"[/.]", fp):
        part = re.sub(r"(_py\d+|py\d+)$", "", part)
        out += [t.lower() for t in re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+", part)]
        out += [t.lower() for t in part.split("_") if t]
    return out
def qtokens(issue):
    toks = [t.lower() for t in WORD.findall(issue)]
    stop = set("the a an and or of to in for is are be with that this it as on at by from not no if you your we i will can should would".split())
    return [t for t in toks if t not in stop and len(t) > 2]

N, avgdl, df = len(recs), 0, collections.Counter()
docs = []
for r in recs:
    d = [path_tokens(c) for c in r["candidates"]]
    docs.append(d)
    avgdl += sum(len(x) for x in d)
    for x in d:
        for t in set(x): df[t] += 1
avgdl /= N
k1, b = 1.5, 0.75
def bm25(q, d):
    s, dl = 0.0, len(d)
    tf = collections.Counter(d)
    for t in q:
        if t not in tf: continue
        idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
        s += idf * (tf[t] * (k1 + 1)) / (tf[t] + k1 * (1 - b + b * dl / avgdl))
    return s
base_hit, base_hit_given = 0, 0
for r, d in zip(recs, docs):
    q = qtokens(r["issue"])
    scores = [bm25(q, x) for x in d]
    best = r["candidates"][max(range(len(d)), key=lambda i: scores[i])]
    if best in r["gold"]: base_hit += 1
    if r["gold_in_list"] and best in r["gold"]: base_hit_given += 1
print(f"\nBM25-over-paths baseline (issue text vs candidate path tokens):")
print(f"  accuracy overall        : {base_hit}/{N} = {100*base_hit/N:.1f}%")
print(f"  accuracy given gold in list: {base_hit_given}/{len(in_list)} = {100*base_hit_given/len(in_list):.1f}%")
print("  (no file CONTENTS are in this dataset, so this is a path-only floor)")

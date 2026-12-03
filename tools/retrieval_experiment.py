#!/usr/bin/env python3
"""retrieval_experiment.py - does CONTENT retrieval find the file that PATH retrieval missed?

Reads snapshots straight out of the 20 GiB competition zip (no extraction), builds a
BM25 index over file CONTENTS, and records the rank of the gold file for each task.

Two things this gets right that a naive lexical index does not:
  * IDENTIFIERS ARE SUB-TOKENISED. "FileProxy" -> file + proxy, "get_span" -> get + span.
    Without this, the query token "proxy" never matches the symbol FileProxy.
  * URLs AND PR BOILERPLATE ARE STRIPPED FROM THE QUERY. Otherwise "github", "issues",
    "com" match almost every file and swamp the informative terms.

Resumable: appends one JSON line per task; re-running skips finished tasks.

Usage:  python retrieval_experiment.py [--ids a,b,c] [--all] [--out FILE]
"""
import argparse, collections, io, json, math, os, pathlib, re, tarfile, time, zipfile

ZIP = os.environ.get("COMPETITION_ZIP", "data/gemma-4-developer-agent.zip")
TASKS = pathlib.Path("data/competition/tasks.jsonl")
RERANK = pathlib.Path("data/user-datasets/gamma4-reranker-data/reranker_records.jsonl")

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SUBT = re.compile(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+")
STOP = set("""the a an and or of to in for is are be with that this it as on at by from not no if you
your we i will can should would use used using make makes made new fix fixes fixed add adds added
update updates updated issue issues pull request template checklist type changes bug feature docs
documentation docstring test tests py pyi yes not none true false http https github com www example""".split())

def stem(t):
    """Very light stemmer: singularise and strip common verb endings."""
    for suf, rep in (("ies", "y"), ("es", ""), ("s", "")):
        if t.endswith(suf) and len(t) > len(suf) + 2:
            return t[: -len(suf)] + rep
    for suf in ("ing", "ed"):
        if t.endswith(suf) and len(t) > len(suf) + 3:
            return t[: -len(suf)]
    return t

def subtokens(text):
    out = []
    for m in IDENT.finditer(text):
        tok = m.group(0)
        out.append(stem(tok.lower()))
        for x in SUBT.findall(tok):
            x = x.lower()
            if x in STOP or len(x) < 3: continue
            out.append(stem(x))
    return [t for t in out if len(t) >= 3 and t not in STOP]

def clean_query(text):
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"[-*\[\]xX ]{0,4}(bug fix|new feature|documentation|tests|other)\s*[-*\[\]xX ]*", " ", text, flags=re.I)
    return text

def path_tokens(fp):
    out = []
    for part in re.split(r"[/.]", fp):
        part = re.sub(r"(_py\d+|py\d+)$", "", part)
        out += [t.lower() for t in SUBT.findall(part)]
        out += [t.lower() for t in part.split("_") if t]
    return [t for t in out if len(t) >= 3 and t not in STOP]

def run_task(zf, instance_id, gold, issue_text, topk=50):
    t0 = time.time()
    try:
        raw = zf.read("snapshots/%s.tgz" % instance_id)
    except KeyError:
        return None
    paths, docs = [], []
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        for m in tf:
            if not m.isfile() or not m.name.endswith((".py", ".pyi")): continue
            name = m.name.split("/", 1)[-1] if m.name.startswith("./") else m.name
            if name.startswith(".git/") or "/.git/" in name: continue
            f = tf.extractfile(m)
            if f is None: continue
            paths.append(name)
            docs.append(subtokens(f.read().decode("utf-8", "ignore")))
    if not docs: return None
    N = len(docs); avgdl = sum(len(d) for d in docs) / N
    df = collections.Counter()
    for d in docs:
        for t in set(d): df[t] += 1
    q = collections.Counter(subtokens(clean_query(issue_text)))
    k1, b = 1.5, 0.75
    content = []
    for d in docs:
        tf = collections.Counter(d); dl = len(d) or 1; s = 0.0
        for t, qn in q.items():
            if t in tf:
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += qn * idf * (tf[t] * (k1 + 1)) / (tf[t] + k1 * (1 - b + b * dl / avgdl))
        content.append(s)
    gold_i = paths.index(gold) if gold in paths else -1
    gold_overlap = len(set(q) & set(docs[gold_i])) if gold_i >= 0 else -1
    ptoks = [set(path_tokens(p)) for p in paths]
    PATH_W = 2.0
    hybrid = [content[i] + PATH_W * sum(1 for t in q if t in ptoks[i]) for i in range(N)]
    def rank_of(scores):
        order = sorted(range(N), key=lambda i: -scores[i])
        for r, i in enumerate(order[:topk], 1):
            if paths[i] == gold: return r
        return -1
    return rank_of(content), rank_of(hybrid), N, time.time() - t0, paths, content, gold_overlap, len(set(q))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default=""); ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default="data/retrieval_results.jsonl")
    ap.add_argument("--show", type=int, default=0)
    ap.add_argument("--emit", default="")
    a = ap.parse_args()
    tasks = {json.loads(l)["instance_id"]: json.loads(l) for l in TASKS.read_text(encoding="utf-8").splitlines() if l.strip()}
    recs = [json.loads(l) for l in RERANK.read_text(encoding="utf-8").splitlines() if l.strip()]
    miss = [r["instance_id"] for r in recs if not r["gold_in_list"]]
    gold = {r["instance_id"]: r["gold"][0] for r in recs}
    ids = list(tasks) if a.all else ([x for x in a.ids.split(",") if x] or miss)
    out = pathlib.Path(a.out)
    done = set()
    if out.exists():
        done = {json.loads(l)["instance_id"] for l in out.read_text(encoding="utf-8").splitlines() if l.strip()}
    zf = zipfile.ZipFile(ZIP)
    todo = [i for i in ids if i not in done]
    print("tasks:", len(ids), "| done:", len(done), "| todo:", len(todo), flush=True)
    for k, iid in enumerate(todo, 1):
        if iid not in tasks or iid not in gold: continue
        r = run_task(zf, iid, gold[iid], tasks[iid]["problem_statement"])
        if r is None:
            print("  [%d/%d] %s SKIP" % (k, len(todo), iid), flush=True); continue
        rc, rh, nf, secs, paths, content, gov, nq = r
        if a.show:
            order = sorted(range(nf), key=lambda i: -content[i])
            print("  top-%d for %s (gold=%s):" % (a.show, iid, gold[iid]))
            for rk, i in enumerate(order[:a.show], 1): print("      %2d %8.2f %s" % (rk, content[i], paths[i]))
        if a.emit:
            order = sorted(range(nf), key=lambda i: -content[i])[:20]
            with pathlib.Path(a.emit).open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"instance_id": iid, "gold": gold[iid],
                                     "candidates": [paths[i] for i in order]}) + "\n")
        rec = {"instance_id": iid, "repo": tasks[iid]["repo"], "gold": gold[iid],
               "rank_content": rc, "rank_hybrid": rh, "files": nf, "seconds": round(secs, 1),
               "was_miss": iid in miss, "gold_query_overlap": gov, "query_terms": nq}
        with out.open("a", encoding="utf-8") as fh: fh.write(json.dumps(rec) + "\n")
        print("  [%d/%d] %-16s rank_content=%-4d rank_hybrid=%-4d files=%-5d overlap=%d/%d %5.1fs" % (k, len(todo), iid, rc, rh, nf, gov, nq, secs), flush=True)
    print("DONE", flush=True)

if __name__ == "__main__":
    main()

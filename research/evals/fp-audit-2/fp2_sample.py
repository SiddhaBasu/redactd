import sys, json, random, collections, numpy as np
sys.path.insert(0, 'research/h1')
import data as D
SETS = ["dev_work", "dev_work_hard", "dev_finance_v2", "dev_finance_hard", "dev_payments_struct"]
OUT = "research/evals/fp-audit-2"
import os; os.makedirs(OUT, exist_ok=True)
for s in SETS:
    docs = D.load("standard", [s])
    fps = []
    for di, d in enumerate(docs):
        t = d["text"]; gm = np.zeros(len(t) + 1, bool)
        for g in d["gold"]: gm[g["start"]:g["end"]] = True
        for fi, sp in enumerate(d["fin"]):
            if not gm[sp.start:sp.end].any():
                fps.append({"di": di, "fi": fi, "id": d["id"], "start": sp.start, "end": sp.end, "type": sp.type, "sources": sp.sources,
                            "guard": bool(D.guarded(d, sp)), "rules": D.protected(sp)})
    tc = collections.Counter(f["type"] for f in fps)
    print(s, "docs", len(docs), "fp spans", len(fps), "guarded", sum(f["guard"] for f in fps), dict(tc.most_common()))
    random.Random(20261220).shuffle(fps)
    json.dump(fps[:80], open(f"{OUT}/sample_{s}.json", "w")); json.dump(len(fps), open(f"{OUT}/n_{s}.json", "w"))

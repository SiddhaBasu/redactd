import sys, json, random, numpy as np
sys.path.insert(0,'research/h1'); import data as D, nameguard as N
A="research/evals/fp-audit-2"
for s in ["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct"]:
    docs=D.load("standard",[s]); first={(x["di"],x["fi"]) for x in json.load(open(f"{A}/sample_{s}.json"))}
    fps=[]
    for di,d in enumerate(docs):
        t=d["text"]; gm=np.zeros(len(t)+1,bool)
        for g in d["gold"]: gm[g["start"]:g["end"]]=True
        for fi,sp in enumerate(d["fin"]):
            if gm[sp.start:sp.end].any(): continue
            v=t[sp.start:sp.end]
            if D.guarded(d,sp) or (sp.type!="DATE" and N.nameish(v)): continue
            fps.append({"di":di,"fi":fi,"id":d["id"],"start":sp.start,"end":sp.end,"type":sp.type,"sources":sp.sources,"guard":False,"rules":False})
    n=len(fps); random.Random(20261221).shuffle(fps); fps=[f for f in fps if (f["di"],f["fi"]) not in first][:40]
    json.dump(fps,open(f"{A}/ung_sample_{s}.json","w")); json.dump(n,open(f"{A}/ung_n_{s}.json","w")); print(s,"unguarded(v2+name) FP",n)

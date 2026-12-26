import sys,json,glob,os,collections,re
sys.path.insert(0,"research/evals/h13-probes"); from a1 import hits,NINO_STRICT
SETS=["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct","eval_gretel_fin","eval_nemotron_fin","dev_nemotron_fin_structured","dev_nemotron_med"]
def shape(v): return re.sub(r"[a-z]","a",re.sub(r"[A-Z]","A",re.sub(r"\d","9",v))).replace("\n","⏎")[:28]
tot=collections.Counter(); shp=collections.defaultdict(collections.Counter); lab=collections.defaultdict(collections.Counter)
for s in SETS:
    c=collections.Counter()
    for l in open(f"data/eval/{s}.jsonl"):
        r=json.loads(l); t=r["text"]; G=r["spans"]
        for rid,a,b,v in hits(t):
            ov=[g for g in G if g["start"]<b and g["end"]>a]
            dr=any(g["tier"]=="direct" for g in ov)
            k="TP" if dr else ("ind" if ov else "FP"); c[(rid,k)]+=1; tot[(rid,k)]+=1
            if k!="TP": shp[rid][shape(v)]+=1; lab[rid][",".join(sorted({g["label"] for g in ov})) or "-"]+=1
    print(s,{f"{r}:{k}":n for (r,k),n in sorted(c.items())})
print("TOTAL",{f"{r}:{k}":n for (r,k),n in sorted(tot.items())})
for r in shp: print("non-TP shapes",r,shp[r].most_common(8),"| gold-overlap labels",lab[r].most_common(5))

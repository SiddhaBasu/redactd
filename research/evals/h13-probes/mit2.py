import sys,json,re,collections
sys.path.insert(0,"research/evals/h13-probes"); from a1 import hits
SETS=["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct","eval_gretel_fin","eval_nemotron_fin","dev_nemotron_fin_structured","dev_nemotron_med"]
c=collections.Counter()
for s in SETS:
    for l in open(f"data/eval/{s}.jsonl"):
        r=json.loads(l); t=r["text"]; lines=t.split("\n"); mx=max(len(x) for x in lines)
        for rid,a,b,v in hits(t):
            tp="TP" if any(g["tier"]=="direct" and g["start"]<b and g["end"]>a for g in r["spans"]) else "FP"
            if "\n" in v:
                br=t.index("\n",a); ls=t.rfind("\n",0,br)+1; pl=br-ls
                c[(rid,"wrap",tp,"soft(prev>=0.8max & >=40)" if pl>=0.8*mx and pl>=40 else "hard")]+=1
            if rid=="email_obfuscated":
                loc=re.split(r"\s+at\s+|\s*[\[(]at[\])]\s*|\s+AT\s+",v)[0]
                br=bool(re.search(r"\[at\]|\(at\)",v)); both=bool(re.search(r"\b(at|AT)\b",v)) and bool(re.search(r"\bdot\b|\[dot\]|\(dot\)",v))
                c[(rid,tp,"bracket/both" if br or both else ("local[._digit-]" if re.search(r"[._\d-]",loc) else "local-plain-word"))]+=1
for k in sorted(c): print(k,c[k])

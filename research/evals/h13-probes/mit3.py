import sys,json,re,collections
sys.path.insert(0,"research/evals/h13-probes"); from a1 import hits
SETS=["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct","eval_gretel_fin","eval_nemotron_fin","dev_nemotron_fin_structured","dev_nemotron_med"]
IIN=re.compile(r"^(4|5[1-5]|2[2-7]|3[47]|6011|65)")
CUE=re.compile(r"(card|visa|master|amex|pan|debit|credit)",re.I)
STOP=set("a an the at in on up to for of is was be look available found located based here there it this that we you they she he logged signed out down over back up me us them".split())
c=collections.Counter()
for s in SETS:
    for l in open(f"data/eval/{s}.jsonl"):
        r=json.loads(l); t=r["text"]
        for rid,a,b,v in hits(t):
            tp="TP" if any(g["tier"]=="direct" and g["start"]<b and g["end"]>a for g in r["spans"]) else "FP"
            if rid=="card_wrapped":
                d=re.sub(r"\D","",v); c[(rid,tp,"IIN&len15-16" ,bool(IIN.match(d)) and len(d) in (15,16))]+=1
                c[(rid,tp,"cue60",bool(CUE.search(t[max(0,a-60):a])))]+=1
            if rid=="email_obfuscated":
                loc=re.split(r"\s+at\s+|\s*[\[(]at[\])]\s*|\s+AT\s+",v)[0]
                c[(rid,tp,"local-not-stopword",loc.lower() not in STOP)]+=1
for k in sorted(c): print(k,c[k])

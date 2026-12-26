import sys,json,re,collections
sys.path.insert(0,"research/evals/h13-probes"); from a1 import hits
SETS=["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct","eval_gretel_fin","eval_nemotron_fin","dev_nemotron_fin_structured","dev_nemotron_med"]
PCUE=re.compile(r"(phone|tel|mobile|mob|cell|call|ring|text|whatsapp|fax|contact|number|no\.?|#|reach)\W{0,12}$",re.I)
PCUE2=re.compile(r"(phone|tel|mobile|mob|cell|call|ring|text|whatsapp|fax|contact|number|reach)",re.I)
NCUE=re.compile(r"(\bNI\b|NINO|national insurance|insurance no|NI no|NI number)",re.I)
def mit(rid,t,a,b,v):
    L=t[max(0,a-40):a]
    if rid=="phone_spaced":
        nd=len(v.replace(" ","")); return {"cue40":bool(PCUE2.search(L)),"len10-11":nd in (10,11)}
    if rid=="uk_nino":
        canon=bool(re.fullmatch(r"[A-Z]{2}(?: ?\d\d){3} ?[A-D]|[A-Z]{2}(?:(?: |[ \t]*\n[ \t]*)\d\d){3}(?: |[ \t]*\n[ \t]*)?[A-D]",v))
        return {"cue40":bool(NCUE.search(L)),"pair-aligned":canon}
    if rid=="email_obfuscated":
        br=bool(re.search(r"\[at\]|\(at\)",v)); both=bool(re.search(r"\b(at|AT)\b",v)) and bool(re.search(r"\bdot\b|\[dot\]|\(dot\)",v))
        return {"bracket-or-both":br or both}
    if rid=="card_wrapped":
        parts=re.split(r"[ \t]*\n[ \t]*",v); ok=all(len(re.sub(r"\D","",p))%4==0 for p in parts[:-1]); return {"wrap-at-4":ok}
    return {}
c=collections.Counter()
for s in SETS:
    for l in open(f"data/eval/{s}.jsonl"):
        r=json.loads(l); t=r["text"]; G=r["spans"]
        for rid,a,b,v in hits(t):
            tp=any(g["tier"]=="direct" and g["start"]<b and g["end"]>a for g in r["spans"])
            for k,ok in mit(rid,t,a,b,v).items(): c[(rid,k,"TP" if tp else "FP",ok)]+=1
for k in sorted(c): print(k,c[k])

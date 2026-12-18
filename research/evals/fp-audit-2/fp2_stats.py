import sys, json, math, collections
sys.path.insert(0,'research/h1'); import data as D, nameguard as N, verifier as V
A="research/evals/fp-audit-2"
SETS=["dev_work","dev_work_hard","dev_finance_v2","dev_finance_hard","dev_payments_struct"]
low=V.make_droppable("lowrisk")
def wilson(k,n,z=1.96):
    p=k/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0,c-h),min(1,c+h)
pre=sys.argv[1] if len(sys.argv)>1 else ""
tot=collections.Counter(); totg=collections.Counter()
for s in SETS:
    docs=D.load("standard",[s]); S=json.load(open(f"{A}/{pre}sample_{s}.json")); n=json.load(open(f"{A}/{pre}n_{s}.json")) if not pre else None
    L=[l.split(None,2) for l in open(f"{A}/{pre}lab_{s}.txt")]
    c=collections.Counter(x[1] for x in L); m=len(L)
    row=[s,str(m)]
    for k in "abcd":
        lo,hi=wilson(c[k],m); row.append(f"{k}={c[k]} ({c[k]/m:.1%} [{lo:.1%},{hi:.1%}])")
    if n: row.append(f"est b spans={c['b']/m*n:.0f} [{wilson(c['b'],m)[0]*n:.0f},{wilson(c['b'],m)[1]*n:.0f}] of {n}")
    print(" | ".join(row))
    for it,x in zip(S,L):
        d=docs[it["di"]]; sp=d["fin"][it["fi"]]; v=d["text"][sp.start:sp.end]
        g=D.guarded(d,sp); ng=g or (sp.type!="DATE" and N.nameish(v)); lr=low(sp,v)
        cat=x[1]; tot[cat]+=1; totg[(cat,"v2")]+=g; totg[(cat,"v2+name")]+=ng; totg[(cat,"lowrisk_droppable_unguarded")]+=(lr and not g)
        totg[(cat,"lowrisk_droppable")]+=lr
        if cat=="b": print("   b", it["type"], "v2" if g else "-", "name" if ng else "-", "lowrisk-droppable" if lr else "", x[2].strip() if len(x)>2 else "")
print(dict(tot)); 
for k in sorted(totg): print(k,totg[k])

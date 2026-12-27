# B13 §0: split Standard-mode spans on dev_payments_struct by markup-name / role / value. Counts only.
import sys,re,json,collections,numpy as np
sys.path.insert(0,'research/h1'); import data as D
rows={json.loads(l)["id"]:json.loads(l) for l in open("data/eval/dev_payments_struct.jsonl")}
docs=D.load("standard",["dev_payments_struct"])
# markup-name token masks
XMLTAG=re.compile(r"</?([A-Za-z_][\w.:-]*)|\s([A-Za-z_][\w.:-]*)=\"")   # element / attribute names
JSONKEY=re.compile(r"\"([^\"\\\n]{1,64})\"\s*:")
SWIFTTAG=re.compile(r"(?m)(?:^|\{)\s*:?(\d{2,3}[A-Z]?):")  # :59F:, {4:
EDISEG=re.compile(r"(?m)(?:^|')([A-Z]{3})\+")
FIXTAG=re.compile(r"(?:^|[\x01|^])(?:A)?(\d{1,5})=")
def markmask(t,dt):
    m=np.zeros(len(t)+1,bool)
    pats=[XMLTAG] if dt.startswith("iso20022") else [JSONKEY] if dt.startswith("json") else [SWIFTTAG] if dt.startswith("swift") else [EDISEG] if dt.startswith("edifact") else [FIXTAG] if dt.startswith("fix") else []
    for p in pats:
        for x in p.finditer(t):
            for g in range(1,(p.groups or 0)+1):
                if x.group(g): m[x.start(g):x.end(g)]=True
    if dt.startswith("csv") or dt.startswith("nacha")==False and False: pass
    if dt.startswith("csv"):
        e=t.find("\n"); m[0:e]=True   # header row
    return m
c=collections.Counter(); bydt=collections.defaultdict(collections.Counter); goldhit=collections.Counter()
for d in docs:
    r=rows[d["id"]]; t=d["text"]; dt=r["doc_type"]; mm=markmask(t,dt)
    gm=np.zeros(len(t)+1,bool); gi=np.zeros(len(t)+1,bool)
    for g in r["spans"]:
        gm[g["start"]:g["end"]]=True
        if g["role"]=="institution": gi[g["start"]:g["end"]]=True
        if mm[g["start"]:g["end"]].any(): goldhit[(dt,g["tier"])]+=1
    for sp in d["fin"]:
        seg=slice(sp.start,sp.end); ov=gm[seg].any()
        if ov:
            k="TP-institution" if gi[seg].any() and not (gm[seg]&~gi[seg]).any() else "TP-party"
        else:
            k="FP-markup-name" if mm[seg].all() else "FP-markup-partial" if mm[seg].any() else "FP-other"
        c[k]+=1; bydt[dt][k]+=1
print(dict(c)); print("gold spans touching a markup-name token:",dict(goldhit))
for dt in sorted(bydt): print(dt,dict(bydt[dt]))
print("---- sources of markup-name FPs")
src=collections.Counter(); leaf=collections.Counter(); anc=collections.Counter(); oth=collections.Counter()
ROLEANC=re.compile(r"<(Dbtr|Cdtr|UltmtDbtr|UltmtCdtr|InitgPty|Ownr|DbtrAgt|CdtrAgt|IntrmyAgt\d|InstgAgt|InstdAgt|Svcr|DbtrAcct|CdtrAcct|RltdPties|RltdAgts)>|</(Dbtr|Cdtr|UltmtDbtr|UltmtCdtr|InitgPty|Ownr|DbtrAgt|CdtrAgt|IntrmyAgt\d|InstgAgt|InstdAgt|Svcr|DbtrAcct|CdtrAcct|RltdPties|RltdAgts)>")
for d in docs:
    r=rows[d["id"]]; t=d["text"]; dt=r["doc_type"]; mm=markmask(t,dt)
    gm=np.zeros(len(t)+1,bool)
    for g in r["spans"]: gm[g["start"]:g["end"]]=True
    for sp in d["fin"]:
        seg=slice(sp.start,sp.end)
        if gm[seg].any(): continue
        if mm[seg].all(): src["rules" if any(s not in ("distilled","propagate","gliner") for s in sp.sources) else "model/propagate"]+=1; continue
        if dt.startswith("iso20022"):
            o=t.rfind("<",0,sp.start); m=re.match(r"<([\w:]+)",t[o:]); leaf[m.group(1) if m else "?"]+=1
            st=[]
            for x in ROLEANC.finditer(t,0,sp.start):
                if x.group(1): st.append(x.group(1))
                elif st: st.pop()
            anc[st[-1] if st else "-"]+=1
        else:
            ls=t.rfind("\n",0,sp.start)+1; oth[(dt, sp.type)]+=1
print(dict(src)); print("ISO FP-other leaf:",leaf.most_common(15)); print("ISO FP-other nearest role ancestor:",anc.most_common())
print("non-ISO FP-other by doc_type,type:",oth.most_common(25))
print("---- rules-backed markup-name FPs")
rb=collections.Counter(); ex=collections.defaultdict(list)
for d in docs:
    r=rows[d["id"]]; t=d["text"]; dt=r["doc_type"]; mm=markmask(t,dt)
    gm=np.zeros(len(t)+1,bool)
    for g in r["spans"]: gm[g["start"]:g["end"]]=True
    for sp in d["fin"]:
        seg=slice(sp.start,sp.end)
        if gm[seg].any() or not mm[seg].all(): continue
        rs=[s for s in sp.sources if s not in ("distilled","propagate","gliner")]
        if rs: k=(dt,sp.type,"+".join(rs)); rb[k]+=1; ex[k].append(len(t[seg]))
for k,v in rb.most_common(12): print(k,v,"len~",sorted(ex[k])[len(ex[k])//2])

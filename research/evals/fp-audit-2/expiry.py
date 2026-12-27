import sys,re,numpy as np
sys.path.insert(0,'research/h1'); import data as D, verifier as V
low=V.make_droppable("lowrisk")
EXP=re.compile(r"^(0[1-9]|1[0-2])\s*/\s*(\d{2}|20\d{2})$")
for s in D.OLD_DEV+D.NEW_DEV:
    docs=D.load("standard",[s]); n=gfp=gtp=ung=0
    for d in docs:
        t=d["text"]; gm=np.zeros(len(t)+1,bool)
        for g in d["gold"]: gm[g["start"]:g["end"]]=True
        for sp in d["fin"]:
            v=t[sp.start:sp.end]
            if sp.type!="DATE" or not EXP.match(v.strip()): continue
            ls=t.rfind("\n",0,sp.start)+1; le=t.find("\n",sp.end); le=len(t) if le<0 else le
            card=any(o.type=="FIN_ID" and ls<=o.start<le for o in d["fin"]) or re.search(r"\b(exp|expiry|expires|valid thru|good thru)\b",t[max(ls,sp.start-40):sp.start],re.I)
            if not card: continue
            n+=1; fp=not gm[sp.start:sp.end].any(); gfp+=fp
            ung+= (not D.guarded(d,sp))
    print(s,"MM/YY DATE findings on card line or after exp label:",n,"gold-unlabelled:",gfp,"unguarded by v2:",ung)

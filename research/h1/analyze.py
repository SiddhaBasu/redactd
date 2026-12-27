"""Error analysis for the verifier (local only: prints dev text to the terminal, never to files or commits).
For each gold entity lost at cut-off THR, show which dropped finding covered it and its OOF probability."""
import sys, os, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D, verifier as V
from sklearn.feature_extraction import FeatureHasher
from sklearn.model_selection import GroupKFold

def oof_probs(docs, R, kind="lgbm", cand_fn=lambda sp: True):
    cand = np.array([not r[5] and cand_fn(docs[r[0]]["fin"][r[1]]) for r in R]); y = np.array([r[4] for r in R]); g = np.array([r[0] for r in R])
    X = V.featurize(R, FeatureHasher(n_features=2 ** 18, input_type="string", alternate_sign=False)); oof = np.ones(len(R))
    ids = np.arange(len(docs))
    for tr_d, te_d in GroupKFold(5).split(ids, groups=ids):
        tr = np.isin(g, tr_d) & cand; te = np.isin(g, te_d) & cand
        oof[te] = V.fit_predict(kind, X[tr], y[tr], X[te])
    return oof, cand, y

if __name__ == "__main__":
    thr = float(sys.argv[1]) if len(sys.argv) > 1 else 0.01; show = "--text" in sys.argv
    docs = D.load("standard"); R = D.rows(docs); oof, cand, y = oof_probs(docs, R)
    n_dir = sum(g["tier"] == "direct" for d in docs for g in d["gold"]); n_ind = sum(g["tier"] == "indirect" for d in docs for g in d["gold"])
    print("direct n", n_dir, "indirect n", n_ind)
    by = collections.defaultdict(dict)
    for (di, fi, *_), p in zip(R, oof): by[di][fi] = p
    lost = collections.Counter()
    for di, d in enumerate(docs):
        t = d["text"]; fin = d["fin"]; keep = collections.defaultdict(bool)
        for fi, sp in enumerate(fin):
            v = t[sp.start:sp.end]
            if D.protected(sp) or by[di].get(fi, 1) >= thr: keep[v] = True
            else: keep[v] |= False
        m0 = np.zeros(len(t) + 1, bool); m1 = np.zeros(len(t) + 1, bool)
        for sp in fin:
            m0[sp.start:sp.end] = True
            if keep[t[sp.start:sp.end]]: m1[sp.start:sp.end] = True
        for g in d["gold"]:
            a, b = g["start"], g["end"]
            if m0[a:b].mean() >= .5 and m1[a:b].mean() < .5:
                cov = [(sp.type, round(by[di].get(fi, 1), 4), "+".join(sp.sources)) for fi, sp in enumerate(fin) if sp.start < b and a < sp.end]
                lost[(g["tier"], g["label"])] += 1
                if show: print(g["tier"], g["label"], repr(t[a:b][:40]), cov, d["set"])
    print(lost)

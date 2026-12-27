"""H1 verifier, 5-fold cross-validation BY DOCUMENT on pooled DEV sets.

    python research/h1/verifier.py [--mode standard|thorough] [--model lgbm|logreg] [--types all|indirect|...] [--tag X]

Outputs: the full curve (FP spans removed vs direct/indirect recall@50 lost) from out-of-fold probabilities, and an
HONEST operating point: each outer fold's cut-off is chosen by an inner 4-fold CV on that fold's training documents
only (max cut-off with inner recall loss <= 0.05 pt direct and <= 0.15 pt indirect, i.e. half the bar), then applied
to the held-out fold. Appends one JSON line per run to research/results.jsonl (numbers only).
"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
import numpy as np
from scipy import sparse
from sklearn.feature_extraction import FeatureHasher
from sklearn.model_selection import GroupKFold
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D

TYPESETS = {
    "all": None,
    "indirect": {"DATE", "ORG", "DEMOGRAPHIC", "HEALTH"},
    "indirect_nohealth": {"DATE", "ORG", "DEMOGRAPHIC"},
    "no_secret_gov_fin": {"DATE", "ORG", "DEMOGRAPHIC", "HEALTH", "NAME", "ADDRESS", "CONTACT", "NETWORK"},
    # risk tiers (EXP-001 write-up): never NAME/CONTACT/GOV_ID/FIN_ID/NETWORK; ADDRESS/SECRET only without an ID-like
    # digit run (>= 4 digits); DATE/ORG/DEMOGRAPHIC/HEALTH always droppable (indirect quasi-identifiers)
    "lowrisk": "lowrisk",
}
def make_droppable(name):
    allowed = TYPESETS[name]
    if allowed is None: return lambda sp, v: True
    if allowed == "lowrisk":
        return lambda sp, v: sp.type in ("DATE", "ORG", "DEMOGRAPHIC", "HEALTH") or (sp.type in ("ADDRESS", "SECRET") and sum(c.isdigit() for c in v) < 4)
    return lambda sp, v: sp.type in allowed

def featurize(R, hasher):
    keys = sorted(R[0][2]); dense = np.array([[r[2][k] for k in keys] for r in R], np.float32)
    sp = hasher.transform([r[3] for r in R])
    return sparse.hstack([sparse.csr_matrix(dense), sp]).tocsr()

def make_model(kind, seed=0):
    if kind == "lgbm":
        import lightgbm as lgb
        return lgb.LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=10,
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.5, reg_lambda=1.0, random_state=seed, verbose=-1)
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import MaxAbsScaler
    return make_pipeline(MaxAbsScaler(), LogisticRegression(C=0.5, max_iter=3000))

def fit_predict(kind, Xtr, ytr, Xte):
    m = make_model(kind); m.fit(Xtr, ytr); return m.predict_proba(Xte)[:, 1]

GRID = np.r_[0.0, np.geomspace(1e-4, 0.004, 20), np.linspace(0.005, 0.2, 40), np.linspace(0.21, 0.95, 38)]

def sweep(docs, R, p, droppable, base):
    out = []
    for t in GRID:
        m = D.apply(docs, R, p, t, droppable)
        out.append({"thr": round(float(t), 4), "fp_removed": round(1 - m["fp_spans"] / base["fp_spans"], 4),
                    "d_lost": round(100 * (base["direct_recall50"] - m["direct_recall50"]), 3),
                    "i_lost": round(100 * (base["indirect_recall50"] - m["indirect_recall50"]), 3)})
    return out

def pick(curve, dmax, imax):
    ok = [c for c in curve if c["d_lost"] <= dmax and c["i_lost"] <= imax]
    return max(ok, key=lambda c: (c["fp_removed"], -c["thr"])) if ok else curve[0]

def subset(docs, R, idx_docs):
    """docs restricted to idx_docs, rows re-indexed."""
    m = {d: k for k, d in enumerate(idx_docs)}
    sd = [docs[d] for d in idx_docs]
    sr = [(m[r[0]],) + tuple(r[1:]) for r in R if r[0] in m]
    return sd, sr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", default="standard"); ap.add_argument("--model", default="lgbm")
    ap.add_argument("--types", default="all"); ap.add_argument("--tag", default=""); ap.add_argument("--nohash", action="store_true"); ap.add_argument("--split", default="doc"); ap.add_argument("--policy", action="store_true")
    a = ap.parse_args(); t0 = time.time()
    docs = D.load(a.mode, policy=a.policy); R = D.rows(docs)
    droppable = make_droppable(a.types)
    def val(r): d = docs[r[0]]; sp = d["fin"][r[1]]; return d["text"][sp.start:sp.end]
    cand = np.array([not r[5] and droppable(docs[r[0]]["fin"][r[1]], val(r)) for r in R])
    y = np.array([r[4] for r in R]); groups = np.array([r[0] for r in R])
    hasher = FeatureHasher(n_features=2 ** 18 if not a.nohash else 2, input_type="string", alternate_sign=False)
    X = featurize(R, hasher)
    base = D.apply(docs, R, np.ones(len(R)), 0.5)
    print(f"docs {len(docs)} findings {len(R)} candidates {cand.sum()} (FP among cand {(y[cand]==0).sum()}) base FP spans {base['fp_spans']} "
          f"direct r50 {base['direct_recall50']} indirect r50 {base['indirect_recall50']} span P {base['span_precision']} FP/1k {base['fp_per_1k_chars']}", flush=True)
    ndoc = len(docs); doc_ids = np.arange(ndoc)
    dgroups = doc_ids if a.split == "doc" else np.array([D.DEV.index(d["set"]) for d in docs])
    gkf = GroupKFold(5 if a.split == "doc" else len(set(dgroups)))
    oof = np.ones(len(R)); honest = np.ones(len(R)); picked = []
    for k, (tr_d, te_d) in enumerate(gkf.split(doc_ids, groups=dgroups)):
        tr_d = set(tr_d); te_d = set(te_d)
        tr = np.array([g in tr_d for g in groups]) & cand; te = np.array([g in te_d for g in groups]) & cand
        oof[te] = fit_predict(a.model, X[tr], y[tr], X[te])
        # inner CV on the training documents to choose the cut-off without touching the test fold
        inner = np.ones(len(R)); trl = np.array(sorted(tr_d))
        for itr_d, ite_d in GroupKFold(4).split(trl, groups=trl):
            s1 = set(trl[itr_d]); s2 = set(trl[ite_d])
            i1 = np.array([g in s1 for g in groups]) & cand; i2 = np.array([g in s2 for g in groups]) & cand
            inner[i2] = fit_predict(a.model, X[i1], y[i1], X[i2])
        sd, sr = subset(docs, R, sorted(tr_d)); mask = np.array([g in tr_d for g in groups])
        ib = D.apply(sd, sr, np.ones(len(sr)), 0.5)
        c = pick(sweep(sd, sr, inner[mask], droppable, ib), 0.05, 0.15); picked.append(c["thr"])
        honest[te] = oof[te] - c["thr"] + 0.5      # shift so a global 0.5 cut-off applies this fold's own cut-off
        print(f"fold {k}: inner pick {c}", flush=True)
    curve = sweep(docs, R, oof, droppable, base)
    hm = D.apply(docs, R, honest, 0.5, droppable)
    op = {"fp_removed": round(1 - hm["fp_spans"] / base["fp_spans"], 4), "d_lost": round(100 * (base["direct_recall50"] - hm["direct_recall50"]), 3),
          "i_lost": round(100 * (base["indirect_recall50"] - hm["indirect_recall50"]), 3)}
    best_at_bar = pick(curve, 0.1, 0.3)
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score(y[cand], oof[cand])
    print("AUC (candidates)", round(auc, 4)); print("honest operating point", op, "thr per fold", picked)
    print("oracle-threshold point at bar (optimistic)", best_at_bar)
    for c in curve[::3]: print("  ", c)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
    rec = {"exp": "EXP-001", "hyp": "H1", "tag": a.tag, "commit": commit, "mode": a.mode, "model": a.model, "types": a.types, "split": a.split, "policy": a.policy, "nohash": a.nohash,
           "sets": D.DEV, "n_docs": len(docs), "n_findings": len(R), "n_candidates": int(cand.sum()), "auc": round(auc, 4),
           "base": {k: base[k] for k in ("direct_recall50", "indirect_recall50", "direct_recall90", "indirect_recall90", "char_precision",
                                         "span_precision", "fp_spans", "fp_per_1k_chars", "char_f2", "doc_direct_recall")},
           "after_honest": {k: hm[k] for k in ("direct_recall50", "indirect_recall50", "direct_recall90", "indirect_recall90", "char_precision",
                                               "span_precision", "fp_spans", "fp_per_1k_chars", "char_f2", "doc_direct_recall")},
           "honest": op, "fold_thr": picked, "oracle_at_bar": best_at_bar, "curve": curve, "secs": round(time.time() - t0)}
    with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    main()

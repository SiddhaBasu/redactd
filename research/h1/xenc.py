"""H1 cross-encoder verifier: ELECTRA-small (Apache-2.0, 14M params, CPU) reads "<type> <left ctx> [[ value ]] <right ctx>"
and predicts P(finding overlaps gold). 5-fold CV by document; out-of-fold probabilities saved to the scratchpad.

    python research/h1/xenc.py [--policy] [--mode standard] [--epochs 3]  -> OOF .npy
    python research/h1/xenc.py --eval OOF.npy [--types lowrisk] [--stack]

Honest cut-off without nested retraining: fold k's cut-off is chosen on the OOF predictions of the OTHER folds only
(cross-fitted threshold), with half the recall budget, then applied to fold k.
"""
from __future__ import annotations
import argparse, json, os, sys, time, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D, verifier as V
from sklearn.model_selection import GroupKFold

ENC = os.environ.get("XENC_DIR", "/tmp/claude-0/s/488585328804/scratchpad/hf/electra-small")
OUT = os.environ.get("XENC_OUT", "/tmp/claude-0/s/488585328804/scratchpad")

def inputs(docs, R):
    xs = []
    for r in R:
        d = docs[r[0]]; sp = d["fin"][r[1]]; t = d["text"]
        L = t[max(0, sp.start - 64):sp.start]; Rr = t[sp.end:sp.end + 64]; v = t[sp.start:sp.end][:80]
        sc = "none" if sp.score is None else f"{int(10 * sp.score)}"
        xs.append(f"{sp.type.lower()} {'+'.join(sorted(sp.sources))} {sc} | {L} [[ {v} ]] {Rr}")
    return xs

def train_predict(xtr, ytr, xte, epochs=3, seed=0):
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.manual_seed(seed); torch.set_num_threads(os.cpu_count())
    tok = AutoTokenizer.from_pretrained(ENC); m = AutoModelForSequenceClassification.from_pretrained(ENC, num_labels=2)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=0.01)
    n = len(xtr); bs = 32; steps = epochs * ((n + bs - 1) // bs)
    sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, s / (0.06 * steps)) * max(0.0, (steps - s) / steps))
    rng = np.random.default_rng(seed); ytr = np.asarray(ytr)
    m.train()
    for ep in range(epochs):
        idx = rng.permutation(n)
        for i in range(0, n, bs):
            b = idx[i:i + bs]; enc = tok([xtr[j] for j in b], truncation=True, max_length=96, padding=True, return_tensors="pt")
            loss = m(**enc, labels=torch.tensor(ytr[b])).loss
            loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sch.step(); opt.zero_grad()
    m.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(xte), 64):
            enc = tok(xte[i:i + 64], truncation=True, max_length=96, padding=True, return_tensors="pt")
            out.append(torch.softmax(m(**enc).logits, -1)[:, 1].numpy())
    return np.concatenate(out) if out else np.zeros(0)

def folds(docs, R):
    g = np.array([r[0] for r in R]); ids = np.arange(len(docs)); f = np.zeros(len(R), int)
    for k, (_, te) in enumerate(GroupKFold(5).split(ids, groups=ids)): f[np.isin(g, te)] = k
    return f

def crossfit_eval(docs, R, oof, droppable, base, fold):
    """Cut-off for fold k chosen on other folds' OOF (half the budget); returns honest metrics + per-fold cut-offs."""
    honest = np.ones(len(R)); thr = []
    g = np.array([r[0] for r in R])
    for k in range(5):
        other = sorted(set(g[fold != k])); sd, sr = V.subset(docs, R, other); mask = fold != k
        ib = D.apply(sd, sr, np.ones(len(sr)), 0.5)
        c = V.pick(V.sweep(sd, sr, oof[mask], droppable, ib), 0.05, 0.15); thr.append(c["thr"])
        honest[fold == k] = oof[fold == k] - c["thr"] + 0.5
    hm = D.apply(docs, R, honest, 0.5, droppable)
    op = {"fp_removed": round(1 - hm["fp_spans"] / base["fp_spans"], 4), "d_lost": round(100 * (base["direct_recall50"] - hm["direct_recall50"]), 3),
          "i_lost": round(100 * (base["indirect_recall50"] - hm["indirect_recall50"]), 3)}
    return op, thr, hm

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--mode", default="standard"); ap.add_argument("--policy", action="store_true")
    ap.add_argument("--epochs", type=int, default=3); ap.add_argument("--eval"); ap.add_argument("--types", default="lowrisk")
    ap.add_argument("--stack", action="store_true"); ap.add_argument("--tag", default="")
    a = ap.parse_args(); t0 = time.time()
    docs = D.load(a.mode, D.OLD_DEV, policy=a.policy); R = D.rows(docs); fold = folds(docs, R)
    y = np.array([r[4] for r in R]); prot = np.array([r[5] for r in R])
    if not a.eval:
        X = inputs(docs, R); oof = np.ones(len(R))
        for k in range(5):
            tr = (fold != k) & ~prot; te = (fold == k) & ~prot
            oof[te] = train_predict([X[i] for i in np.where(tr)[0]], y[tr], [X[i] for i in np.where(te)[0]], a.epochs)
            print(f"fold {k} done {time.time() - t0:.0f}s", flush=True)
        path = f"{OUT}/xenc_oof_{a.mode}_{'policy' if a.policy else 'raw'}.npy"; np.save(path, oof); print("saved", path); return
    oof = np.load(a.eval); droppable = V.make_droppable(a.types)
    if a.stack:   # average with the LightGBM OOF (rank-free mean of probabilities)
        import analyze as A
        lg, _, _ = A.oof_probs(docs, R, "logreg"); oof = np.where(prot, 1.0, 0.5 * oof + 0.5 * lg)
    def val(r): d = docs[r[0]]; sp = d["fin"][r[1]]; return d["text"][sp.start:sp.end]
    cand = np.array([not r[5] and droppable(docs[r[0]]["fin"][r[1]], val(r)) for r in R])
    base = D.apply(docs, R, np.ones(len(R)), 0.5)
    from sklearn.metrics import roc_auc_score
    auc = roc_auc_score(y[cand], oof[cand]); op, thr, hm = crossfit_eval(docs, R, oof, droppable, base, fold)
    curve = V.sweep(docs, R, oof, droppable, base)
    print("AUC", round(auc, 4), "honest", op, "thr", thr); print("oracle at bar", V.pick(curve, 0.1, 0.3))
    for c in curve[::4]: print("  ", c)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
    keys = ("direct_recall50", "indirect_recall50", "direct_recall90", "indirect_recall90", "char_precision", "span_precision", "fp_spans", "fp_per_1k_chars", "char_f2", "doc_direct_recall")
    rec = {"exp": "EXP-001", "hyp": "H1", "tag": a.tag, "commit": commit, "mode": a.mode, "model": "electra-small-xenc" + ("+logreg" if a.stack else ""),
           "types": a.types, "split": "doc", "policy": a.policy, "auc": round(auc, 4), "base": {k: base[k] for k in keys},
           "after_honest": {k: hm[k] for k in keys}, "honest": op, "fold_thr": thr, "threshold_choice": "cross-fitted",
           "oracle_at_bar": V.pick(curve, 0.1, 0.3), "curve": curve, "secs": round(time.time() - t0)}
    with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    main()

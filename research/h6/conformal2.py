"""H6 v2: conformal cut-offs for the H1 verifier, calibrated on data nobody tuned on (CRITIQUE-H1-H6-H10, DECISIONS 18 Dec).

Verifier (LightGBM, H1 features) is trained ONLY on the old dev sets (rules/thresholds were tuned there). Its scores
on the untuned synthetic sets (dev_work, dev_finance_v2, dev_work_hard, dev_finance_hard, dev_payments_struct) are
then used for calibration and testing, with the DOCUMENT as the unit:
  loss_i(t) = fraction of document i's baseline-caught gold entities (direct; indirect separately) lost at cut-off t.
Procedures (alpha_d for direct, alpha_i for indirect, both must hold):
  CRC  : expectation guarantee (Angelopoulos et al. 2022).
  LTT  : P(E[loss] <= alpha) >= 1 - delta via Hoeffding-Bentkus p-values, fixed-sequence over increasing t, Bonferroni over the 2 tiers.
Tests:
  random : 20 random 50/50 document splits of the pooled untuned sets.
  shift  : calibrate on the work sets, test on the finance+payments sets, and the reverse (what users experience).
Also prints the threshold-vs-miss-rate curve (doc-level direct and indirect miss rate per cut-off) on the untuned sets.

    python research/h6/conformal2.py [--nameguard] --alpha_d 0.01 --alpha_i 0.02 [--delta 0.1]
"""
from __future__ import annotations
import argparse, collections, json, os, subprocess, sys
import numpy as np
from scipy import sparse
from sklearn.feature_extraction import FeatureHasher
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "../h1")); sys.path.insert(0, H)
import data as D, verifier2 as V2
from conformal import doc_losses, hb_pvalue, GRID

WORK = ["dev_work", "dev_work_hard"]; FIN = ["dev_finance_v2", "dev_finance_hard", "dev_payments_struct"]

def scores(nameguard):
    docs = D.load("standard", D.DEV); R = D.rows(docs)
    guard = np.array([D.guarded(docs[r[0]], docs[r[0]]["fin"][r[1]]) for r in R])
    if nameguard:
        import nameguard as N
        guard |= np.array([sp.type != "DATE" and N.nameish(docs[r[0]]["text"][sp.start:sp.end]) for r in R for sp in [docs[r[0]]["fin"][r[1]]]])
    y = np.array([r[4] for r in R]); g = np.array([r[0] for r in R])
    w = np.array([0.5 if docs[r[0]]["set"] == "eval_gretel_fin" else 1.0 for r in R])
    keys = ["score", "n_sources"] + [k for k in sorted(R[0][2]) if k not in ("score", "n_sources")]
    X = sparse.hstack([sparse.csr_matrix(np.array([[r[2][k] for k in keys] for r in R], np.float32)),
                       FeatureHasher(2 ** 18, input_type="string", alternate_sign=False).transform([r[3] for r in R])]).tocsr()
    old = np.array([docs[r[0]]["set"] in D.OLD_DEV for r in R])
    tr = old & ~guard; te = ~old & ~guard
    p = np.full(len(R), 2.0); p[te] = V2.fit_predict("lgbm", X[tr], y[tr], w[tr], X[te])
    new_idx = sorted(set(g[~old])); sd, sr = V2.V.subset(docs, R, new_idx); pm = p[np.isin(g, new_idx)]
    return sd, sr, pm

def threeway(a):
    """Per split: train verifier on OLD_DEV + a random third of the untuned docs, calibrate on another third, test on the
    last third (disjoint by document). Returns per-split outcomes for CRC and LTT."""
    docs = D.load("standard", D.DEV); R = D.rows(docs)
    guard = np.array([D.guarded(docs[r[0]], docs[r[0]]["fin"][r[1]]) for r in R])
    y = np.array([r[4] for r in R]); g = np.array([r[0] for r in R])
    w = np.array([0.5 if docs[r[0]]["set"] == "eval_gretel_fin" else 1.0 for r in R])
    keys = ["score", "n_sources"] + [k for k in sorted(R[0][2]) if k not in ("score", "n_sources")]
    X = sparse.hstack([sparse.csr_matrix(np.array([[r[2][k] for k in keys] for r in R], np.float32)),
                       FeatureHasher(2 ** 18, input_type="string", alternate_sign=False).transform([r[3] for r in R])]).tocsr()
    old_docs = np.array([i for i, d in enumerate(docs) if d["set"] in D.OLD_DEV]); new_docs = np.array([i for i, d in enumerate(docs) if d["set"] not in D.OLD_DEV])
    rng = np.random.default_rng(1); res = collections.defaultdict(list)
    for s in range(a.splits):
        perm = rng.permutation(new_docs); k = len(perm) // 3
        trn, cal_d, te_d = perm[:k], perm[k:2 * k], perm[2 * k:]
        tr = np.isin(g, np.r_[old_docs, trn]) & ~guard; ev_docs = np.sort(np.r_[cal_d, te_d]); ev = np.isin(g, ev_docs) & ~guard
        p = np.full(len(R), 2.0); p[ev] = V2.fit_predict("lgbm", X[tr], y[tr], w[tr], X[ev])
        sd, sr = V2.V.subset(docs, R, ev_docs); pm = p[np.isin(g, ev_docs)]
        ld, li, fp, cd, ci, f0 = doc_losses(sd, sr, pm, lambda sp, v: True)
        Ld = np.where(cd[:, None] > 0, ld / np.maximum(cd[:, None], 1), 0.0); Li = np.where(ci[:, None] > 0, li / np.maximum(ci[:, None], 1), 0.0)
        pos = {d: i for i, d in enumerate(ev_docs)}; cal = np.array([pos[d] for d in cal_d]); te = np.array([pos[d] for d in te_d])
        for name, j in choose(Ld, Li, cal, a).items():
            r = outcome(j, te, Ld, Li, ld, li, cd, ci, fp, f0, a)
            if r: r["holds_pooled"] = bool(r["pooled_loss_d"] <= a.alpha_d and r["pooled_loss_i"] <= a.alpha_i)
            res["threeway_" + name].append(r)
        print(f"split {s}: " + " ".join(f"{n}={res['threeway_' + n][-1] and round(res['threeway_' + n][-1]['fp_removed'], 3)}" for n in ("crc", "ltt")), flush=True)
    return res

def choose(Ld, Li, cal, a):
    n = len(cal)
    ok = [(n / (n + 1)) * Ld[cal, j].mean() + 1 / (n + 1) <= a.alpha_d and (n / (n + 1)) * Li[cal, j].mean() + 1 / (n + 1) <= a.alpha_i for j in range(len(GRID))]
    jc = max([j for j in range(len(GRID)) if all(ok[: j + 1])], default=-1)
    jl = -1
    for j in range(len(GRID)):
        if hb_pvalue(Ld[cal, j].mean(), n, a.alpha_d) <= a.delta / 2 and hb_pvalue(Li[cal, j].mean(), n, a.alpha_i) <= a.delta / 2: jl = j
        else: break
    return {"crc": jc, "ltt": jl}

def outcome(j, te, Ld, Li, ld, li, cd, ci, fp, f0, a):
    if j < 0: return None
    r = {"t": float(GRID[j]), "doc_loss_d": float(Ld[te, j].mean()), "doc_loss_i": float(Li[te, j].mean()),
         "pooled_loss_d": float(ld[te, j].sum() / max(1, cd[te].sum())), "pooled_loss_i": float(li[te, j].sum() / max(1, ci[te].sum())),
         "fp_removed": float(fp[te, j].sum() / max(1, f0[te].sum()))}
    r["holds"] = bool(r["doc_loss_d"] <= a.alpha_d and r["doc_loss_i"] <= a.alpha_i)
    r["holds_pooled"] = bool(r["pooled_loss_d"] <= a.alpha_d and r["pooled_loss_i"] <= a.alpha_i)
    return r

def summarise(rs):
    v = [r for r in rs if r]
    if not v: return {"n_valid": 0}
    return {"n_valid": len(v), "holds": sum(r["holds"] for r in v), "holds_pooled": sum(r.get("holds_pooled", False) for r in v),
            "pooled_loss_i_max": round(max(r["pooled_loss_i"] for r in v), 5), "pooled_loss_d_max": round(max(r["pooled_loss_d"] for r in v), 5), "fp_removed_mean": round(float(np.mean([r["fp_removed"] for r in v])), 4),
            "fp_removed_min": round(float(np.min([r["fp_removed"] for r in v])), 4), "t_median": round(float(np.median([r["t"] for r in v])), 4),
            "doc_loss_d_max": round(max(r["doc_loss_d"] for r in v), 5), "doc_loss_i_max": round(max(r["doc_loss_i"] for r in v), 5),
            "pooled_loss_d_mean": round(float(np.mean([r["pooled_loss_d"] for r in v])), 5)}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nameguard", action="store_true")
    ap.add_argument("--alpha_d", type=float, default=0.01); ap.add_argument("--alpha_i", type=float, default=0.02)
    ap.add_argument("--delta", type=float, default=0.1); ap.add_argument("--splits", type=int, default=20); ap.add_argument("--tag", default="")
    ap.add_argument("--cache"); ap.add_argument("--threeway", action="store_true"); a = ap.parse_args()
    if a.threeway:
        res = threeway(a); summ = {k: summarise(v) for k, v in res.items()}
        for k, v in summ.items(): print(k, v)
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
        rec = {"exp": "EXP-002", "hyp": "H6", "protocol": "v3-threeway", "guard": "v3", "tag": a.tag, "commit": commit, "alpha_d": a.alpha_d,
               "alpha_i": a.alpha_i, "delta": a.delta, "splits": a.splits, "summary": summ}
        with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as fh: fh.write(json.dumps(rec) + "\n")
        return
    if a.cache and os.path.exists(a.cache):
        z = np.load(a.cache, allow_pickle=True); ld, li, fp, cd, ci, f0, sets = (z[k] for k in ("ld", "li", "fp", "cd", "ci", "f0", "sets"))
    else:
        sd, sr, pm = scores(a.nameguard)
        ld, li, fp, cd, ci, f0 = doc_losses(sd, sr, pm, lambda sp, v: True); sets = np.array([d["set"] for d in sd])
        if a.cache: np.savez(a.cache, ld=ld, li=li, fp=fp, cd=cd, ci=ci, f0=f0, sets=sets)
    Ld = np.where(cd[:, None] > 0, ld / np.maximum(cd[:, None], 1), 0.0); Li = np.where(ci[:, None] > 0, li / np.maximum(ci[:, None], 1), 0.0)
    nd = len(sets)
    print("threshold-vs-miss-rate curve (untuned sets, doc-mean loss, pooled FP removed):")
    for j in range(0, len(GRID), 8):
        print(f"  t={GRID[j]:.4f} direct_miss={Ld[:, j].mean():.5f} indirect_miss={Li[:, j].mean():.5f} fp_removed={fp[:, j].sum() / f0.sum():.4f}")
    rng = np.random.default_rng(0); res = collections.defaultdict(list)
    for s in range(a.splits):
        perm = rng.permutation(nd); cal, te = perm[: nd // 2], perm[nd // 2:]
        for k, j in choose(Ld, Li, cal, a).items(): res["random_" + k].append(outcome(j, te, Ld, Li, ld, li, cd, ci, fp, f0, a))
    w = np.isin(sets, WORK); f = np.isin(sets, FIN)
    for name, cal, te in (("shift_work_to_fin", np.where(w)[0], np.where(f)[0]), ("shift_fin_to_work", np.where(f)[0], np.where(w)[0])):
        for k, j in choose(Ld, Li, cal, a).items(): res[name + "_" + k].append(outcome(j, te, Ld, Li, ld, li, cd, ci, fp, f0, a))
    summ = {}
    for k, rs in res.items():
        summ[k] = summarise(rs) if k.startswith("random") else (rs[0] if rs else None)
        print(k, summ[k])
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
    rec = {"exp": "EXP-002", "hyp": "H6", "protocol": "v2", "tag": a.tag, "commit": commit, "train_sets": D.OLD_DEV, "cal_test_sets": D.NEW_DEV,
           "nameguard": a.nameguard, "guard": "v3", "alpha_d": a.alpha_d, "alpha_i": a.alpha_i, "delta": a.delta, "splits": a.splits, "n_docs": int(nd), "summary": summ}
    with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as fh: fh.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    main()

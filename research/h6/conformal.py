"""H6: conformal risk control (CRC) and Learn-then-Test (LTT) cut-offs for the H1 verifier on DEV docs.

For each of 20 random 50/50 calibration/test splits by document:
  loss_i(t) = per-document fraction of gold entities (direct, and separately indirect) that are covered at baseline but
              lost once the verifier drops values with P < t. Monotone non-decreasing in t, bounded in [0, 1].
  CRC (Angelopoulos et al. 2022): t_hat = max t with (n/(n+1)) * mean_cal(loss(t)) + 1/(n+1) <= alpha  =>  E[test loss] <= alpha.
  LTT (Angelopoulos et al. 2021), delta = 0.05: t_hat = max t such that the Hoeffding-Bentkus p-value for
      H0: E[loss(t)] > alpha is <= delta, scanning t upward (fixed-sequence testing, stop at the first failure)
      => P(E[test loss] <= alpha) >= 1 - delta.
Reports per split: chosen t, realised test loss (doc-mean and pooled entity loss), FP spans removed.
KEEP (LEDGER): the promised bound holds in >= 19/20 splits without collapsing precision.

    python research/h6/conformal.py --scores OOF.npy | --model logreg [--policy] [--types lowrisk] --alpha_d 0.005 --alpha_i 0.01
"""
from __future__ import annotations
import argparse, collections, json, os, subprocess, sys
import numpy as np
from scipy import stats
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "../h1"))
import data as D, verifier as V

GRID = np.r_[0.0, np.geomspace(1e-4, 0.9, 120)]

def doc_losses(docs, R, p, droppable):
    """-> arrays [n_docs, len(GRID)] of lost direct entities, lost indirect entities, removed FP spans; plus per-doc
    counts of baseline-covered direct/indirect entities and baseline FP spans."""
    by = collections.defaultdict(dict)
    for (di, fi, *_), pi in zip(R, p): by[di][fi] = pi
    nd = len(docs); G = len(GRID)
    ld = np.zeros((nd, G)); li = np.zeros((nd, G)); fp = np.zeros((nd, G)); cd = np.zeros(nd); ci = np.zeros(nd); f0 = np.zeros(nd)
    for di, d in enumerate(docs):
        t = d["text"]; fin = d["fin"]; n = len(t)
        # per value: drop level = max P over occurrences, or +inf if any occurrence is protected/not droppable
        lvl = {}
        for fi, sp in enumerate(fin):
            v = t[sp.start:sp.end]; q = np.inf if (D.protected(sp) or not droppable(sp, v)) else by[di].get(fi, 1.0)
            lvl[v] = max(lvl.get(v, -1), q)
        m0 = np.zeros(n + 1, bool)
        for sp in fin: m0[sp.start:sp.end] = True
        gold = [(g["start"], g["end"], g["tier"]) for g in d["gold"] if m0[g["start"]:g["end"]].mean() >= 0.5]
        cd[di] = sum(1 for g in gold if g[2] == "direct"); ci[di] = sum(1 for g in gold if g[2] == "indirect")
        gm = np.zeros(n + 1, bool)
        for g in d["gold"]: gm[g["start"]:g["end"]] = True
        levels = sorted(set(x for x in lvl.values() if np.isfinite(x)))
        # evaluate only at distinct levels, then fill the grid (loss changes only when t crosses a level)
        cache = {}
        def at(tt):
            key = sum(1 for x in levels if x < tt)
            if key in cache: return cache[key]
            m = np.zeros(n + 1, bool); spans = []
            for sp in fin:
                if lvl[t[sp.start:sp.end]] >= tt: m[sp.start:sp.end] = True; spans.append((sp.start, sp.end))
            a = sum(1 for s, e, k in gold if k == "direct" and m[s:e].mean() < .5); b = sum(1 for s, e, k in gold if k == "indirect" and m[s:e].mean() < .5)
            mm = np.zeros(n + 1, bool)
            for s, e in spans: mm[s:e] = True
            fps = _fp_spans(mm, gm, n)
            cache[key] = (a, b, fps); return cache[key]
        base_fp = _fp_spans(m0, gm, n); f0[di] = base_fp
        for j, tt in enumerate(GRID):
            a, b, fps = at(tt); ld[di, j] = a; li[di, j] = b; fp[di, j] = base_fp - fps
    return ld, li, fp, cd, ci, f0

def _fp_spans(m, gm, n):
    """merged predicted spans with no gold char (score.py's fp_spans)."""
    c = 0; i = 0
    while i < n:
        if m[i]:
            j = i
            while j < n and m[j]: j += 1
            c += not gm[i:j].any(); i = j
        else: i += 1
    return c

def hb_pvalue(rhat, n, alpha):
    """Hoeffding-Bentkus p-value for H0: mean loss > alpha (losses in [0,1])."""
    if rhat >= alpha: return 1.0
    h = rhat * np.log(rhat / alpha) + (1 - rhat) * np.log((1 - rhat) / (1 - alpha)) if rhat > 0 else -np.log(1 - alpha)
    hoeff = np.exp(-n * h); bent = np.e * stats.binom.cdf(np.ceil(n * rhat), n, alpha)
    return min(hoeff, bent)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scores"); ap.add_argument("--model", default="logreg")
    ap.add_argument("--policy", action="store_true"); ap.add_argument("--types", default="lowrisk"); ap.add_argument("--mode", default="standard")
    ap.add_argument("--alpha_d", type=float, default=0.005); ap.add_argument("--alpha_i", type=float, default=0.01)
    ap.add_argument("--delta", type=float, default=0.05); ap.add_argument("--splits", type=int, default=20); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    docs = D.load(a.mode, policy=a.policy); R = D.rows(docs); dr = V.make_droppable(a.types)
    if a.scores: p = np.load(a.scores)
    else:
        import analyze as A
        p, _, _ = A.oof_probs(docs, R, a.model)
    ld, li, fp, cd, ci, f0 = doc_losses(docs, R, p, dr)
    Ld = np.where(cd[:, None] > 0, ld / np.maximum(cd[:, None], 1), 0.0); Li = np.where(ci[:, None] > 0, li / np.maximum(ci[:, None], 1), 0.0)
    rng = np.random.default_rng(0); nd = len(docs); res = collections.defaultdict(list)
    for s in range(a.splits):
        perm = rng.permutation(nd); cal, te = perm[: nd // 2], perm[nd // 2:]; n = len(cal)
        # CRC: largest grid t whose adjusted calibration risk is within alpha for BOTH tiers (losses monotone in t)
        ok = [(n / (n + 1)) * Ld[cal, j].mean() + 1 / (n + 1) <= a.alpha_d and (n / (n + 1)) * Li[cal, j].mean() + 1 / (n + 1) <= a.alpha_i for j in range(len(GRID))]
        jc = max([j for j in range(len(GRID)) if all(ok[: j + 1])], default=0)
        # LTT fixed-sequence: walk up the grid while both null hypotheses are rejected at delta/2 each (Bonferroni)
        jl = -1
        for j in range(len(GRID)):
            if hb_pvalue(Ld[cal, j].mean(), n, a.alpha_d) <= a.delta / 2 and hb_pvalue(Li[cal, j].mean(), n, a.alpha_i) <= a.delta / 2: jl = j
            else: break
        for name, j in (("crc", jc), ("ltt", jl)):
            if j < 0: res[name].append(None); continue
            r = {"t": float(GRID[j]), "test_doc_loss_d": float(Ld[te, j].mean()), "test_doc_loss_i": float(Li[te, j].mean()),
                 "test_pooled_loss_d": float(ld[te, j].sum() / max(1, cd[te].sum())), "test_pooled_loss_i": float(li[te, j].sum() / max(1, ci[te].sum())),
                 "fp_removed": float(fp[te, j].sum() / max(1, f0[te].sum()))}
            r["holds"] = bool(r["test_doc_loss_d"] <= a.alpha_d and r["test_doc_loss_i"] <= a.alpha_i)
            r["holds_pooled"] = bool(r["test_pooled_loss_d"] <= a.alpha_d and r["test_pooled_loss_i"] <= a.alpha_i)
            res[name].append(r)
    summ = {}
    for name, rs in res.items():
        rs2 = [r for r in rs if r]
        summ[name] = {"n_valid": len(rs2), "holds": sum(r["holds"] for r in rs2), "holds_pooled": sum(r["holds_pooled"] for r in rs2),
                      "fp_removed_mean": round(float(np.mean([r["fp_removed"] for r in rs2])), 4) if rs2 else 0,
                      "fp_removed_min": round(float(np.min([r["fp_removed"] for r in rs2])), 4) if rs2 else 0,
                      "t_median": float(np.median([r["t"] for r in rs2])) if rs2 else None,
                      "test_doc_loss_d_max": round(max(r["test_doc_loss_d"] for r in rs2), 5) if rs2 else None,
                      "test_doc_loss_i_max": round(max(r["test_doc_loss_i"] for r in rs2), 5) if rs2 else None,
                      "test_pooled_loss_d_mean": round(float(np.mean([r["test_pooled_loss_d"] for r in rs2])), 5) if rs2 else None}
        print(name, summ[name])
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
    rec = {"exp": "EXP-002", "hyp": "H6", "tag": a.tag, "commit": commit, "mode": a.mode, "scores": os.path.basename(a.scores) if a.scores else a.model,
           "policy": a.policy, "types": a.types, "alpha_d": a.alpha_d, "alpha_i": a.alpha_i, "delta": a.delta, "splits": a.splits, "summary": summ}
    with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    main()

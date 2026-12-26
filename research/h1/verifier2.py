"""H1 verifier, protocol v2 (after the FP audit and the supervisor's 18 Dec decisions).

- Candidates: finalised Standard-mode findings that pass the never-un-redact guard (data.guarded: no rule/checksum
  backing, not NAME/CONTACT/GOV_ID/FIN_ID/NETWORK, no digits unless a DATE, no DOB cue, no credential/ID label on the
  left, no ADDRESS/DEMOGRAPHIC/SECRET on a line holding a person-name finding). Everything else is never dropped.
- Train on all 9 dev sets (Gretel weighted 0.5: audit found 7.3% of its "FPs" are real PII); 5-fold CV by document.
- Bar measured on PRIMARY sets pooled (two Nemotron dev sets + four synthetic work/finance sets); Gretel, medical and
  payments reported separately.
- Honest operating point: per outer fold, cut-off chosen by inner 4-fold CV on that fold's training docs, using only
  PRIMARY training docs, with half the recall budget (0.05 pt direct, 0.15 pt indirect).

    python research/h1/verifier2.py --model logreg|lgbm|twofeat [--split doc|set] [--policy] [--tag X]
"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
import numpy as np
from scipy import sparse
from sklearn.feature_extraction import FeatureHasher
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D, verifier as V

KEYS = ("direct_recall50", "indirect_recall50", "direct_recall90", "indirect_recall90", "direct_entity_recall_all", "indirect_entity_recall_all",
        "char_precision", "span_precision", "fp_spans", "fp_per_1k_chars", "char_f2", "doc_direct_recall", "direct_n", "indirect_n")
GRID = np.r_[0.0, np.geomspace(1e-4, 0.004, 15), np.linspace(0.005, 0.2, 40), np.linspace(0.21, 0.9, 24)]

def fit_predict(kind, Xtr, ytr, wtr, Xte, seed=0):
    if kind == "twofeat": Xtr, Xte = Xtr[:, :2], Xte[:, :2]
    m = V.make_model("lgbm" if kind == "lgbm" else "logreg", seed)
    if kind == "lgbm": m.fit(Xtr, ytr, sample_weight=wtr)
    else: m.fit(Xtr, ytr, logisticregression__sample_weight=wtr)
    return m.predict_proba(Xte)[:, 1]

def metrics(docs, R, p, thr):
    return D.apply(docs, R, p, thr)

def curve_on(docs, R, p, base, grid=GRID):
    out = []
    for t in grid:
        m = D.apply(docs, R, p, t)
        out.append({"thr": round(float(t), 5), "fp_removed": round(1 - m["fp_spans"] / base["fp_spans"], 4),
                    "d_lost": round(100 * (base["direct_recall50"] - m["direct_recall50"]), 3),
                    "i_lost": round(100 * (base["indirect_recall50"] - m["indirect_recall50"]), 3),
                    "d_ent_lost": round(100 * (base["direct_entity_recall_all"] - m["direct_entity_recall_all"]), 3)})
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default="logreg"); ap.add_argument("--split", default="doc")
    ap.add_argument("--policy", action="store_true"); ap.add_argument("--tag", default=""); ap.add_argument("--gretel_w", type=float, default=0.5)
    ap.add_argument("--save_oof"); ap.add_argument("--noguard", action="store_true"); ap.add_argument("--nameguard", action="store_true"); ap.add_argument("--nolex", action="store_true")
    a = ap.parse_args(); t0 = time.time()
    docs = D.load("standard", D.DEV, policy=a.policy); R = D.rows(docs)
    guard = np.array([D.protected(docs[r[0]]["fin"][r[1]]) if a.noguard else D.guarded(docs[r[0]], docs[r[0]]["fin"][r[1]]) for r in R])
    if a.nameguard:
        import nameguard as N
        guard |= np.array([sp.type != "DATE" and N.nameish(docs[r[0]]["text"][sp.start:sp.end]) for r in R for sp in [docs[r[0]]["fin"][r[1]]]])
    cand = ~guard; y = np.array([r[4] for r in R]); g = np.array([r[0] for r in R])
    w = np.array([a.gretel_w if docs[r[0]]["set"] == "eval_gretel_fin" else 1.0 for r in R])
    # put score and n_sources first so "twofeat" can slice them
    LEX_DENSE = ("n_occ", "n_occ_text", "doc_len")
    keys = ["score", "n_sources"] + [k for k in sorted(R[0][2]) if k not in ("score", "n_sources") and not (a.nolex and k in LEX_DENSE)]
    if a.nolex: R = [r[:3] + ([x for x in r[3] if not x.startswith(("V:", "SH="))],) + r[4:] for r in R]
    dense = np.array([[r[2][k] for k in keys] for r in R], np.float32)
    X = sparse.hstack([sparse.csr_matrix(dense), FeatureHasher(2 ** 18, input_type="string", alternate_sign=False).transform([r[3] for r in R])]).tocsr()
    is_prim = np.array([d["set"] in D.PRIMARY for d in docs])
    prim_docs = np.where(is_prim)[0]
    def sub(idx): return V.subset(docs, R, sorted(idx))
    P_docs, P_R = sub(prim_docs); rowmap_prim = np.isin(g, prim_docs)
    base = D.apply(P_docs, P_R, np.ones(len(P_R)) * 2, 0.5)
    print(f"docs {len(docs)} (primary {len(prim_docs)}) findings {len(R)} candidates {cand.sum()} FP among cand {(y[cand] == 0).sum()} | primary base: "
          + " ".join(f"{k}={base[k]}" for k in KEYS), flush=True)
    ids = np.arange(len(docs))
    dgroups = ids if a.split == "doc" else np.array([D.DEV.index(d["set"]) for d in docs])
    nf = 5 if a.split == "doc" else len(set(dgroups))
    oof = np.full(len(R), 2.0); honest = np.full(len(R), 2.0); picked = []; unseen = np.zeros(len(R), bool)
    vals = np.array([docs[r[0]]["text"][docs[r[0]]["fin"][r[1]].start:docs[r[0]]["fin"][r[1]].end] for r in R], dtype=object)
    for k, (tr_d, te_d) in enumerate(GroupKFold(nf).split(ids, groups=dgroups)):
        tr = np.isin(g, tr_d) & cand; te = np.isin(g, te_d) & cand
        oof[te] = fit_predict(a.model, X[tr], y[tr], w[tr], X[te])
        seen = set(vals[np.isin(g, tr_d)]); unseen[te] = [v not in seen for v in vals[te]]
        inner = np.full(len(R), 2.0)
        for i1d, i2d in GroupKFold(4).split(tr_d, groups=tr_d):
            i1 = np.isin(g, tr_d[i1d]) & cand; i2 = np.isin(g, tr_d[i2d]) & cand
            inner[i2] = fit_predict(a.model, X[i1], y[i1], w[i1], X[i2])
        ptr = np.intersect1d(tr_d, prim_docs)
        if len(ptr) == 0: ptr = tr_d
        sd, sr = sub(ptr); msk = np.isin(g, ptr)
        ib = D.apply(sd, sr, np.ones(len(sr)) * 2, 0.5)
        c = V.pick(curve_on(sd, sr, inner[msk], ib), 0.05, 0.15); picked.append(c["thr"])
        honest[te] = oof[te] - c["thr"] + 0.5
        print(f"fold {k}: picked {c}", flush=True)
    hm = D.apply(P_docs, P_R, honest[rowmap_prim], 0.5)
    op = {"fp_removed": round(1 - hm["fp_spans"] / base["fp_spans"], 4), "d_lost": round(100 * (base["direct_recall50"] - hm["direct_recall50"]), 3),
          "i_lost": round(100 * (base["indirect_recall50"] - hm["indirect_recall50"]), 3),
          "d_ent_lost": round(100 * (base["direct_entity_recall_all"] - hm["direct_entity_recall_all"]), 3),
          "direct_mentions_lost": int(round((base["direct_recall50"] - hm["direct_recall50"]) * base["direct_n"]))}
    curve = curve_on(P_docs, P_R, oof[rowmap_prim], base)
    pc = cand & rowmap_prim
    auc = roc_auc_score(y[pc], oof[pc]) if len(set(y[pc])) > 1 else None
    ceiling = D.apply(P_docs, P_R, np.where(cand[rowmap_prim] & (y[rowmap_prim] == 0), 0.0, 2.0), 0.5)
    ceil = round(1 - ceiling["fp_spans"] / base["fp_spans"], 4)
    pu = pc & unseen
    auc_unseen = roc_auc_score(y[pu], oof[pu]) if pu.sum() and len(set(y[pu])) > 1 else None
    tp_u = pu & (y == 1); tp_s = pc & ~unseen & (y == 1)
    loss_unseen = float((honest[tp_u] < 0.5).mean()) if tp_u.sum() else None; loss_seen = float((honest[tp_s] < 0.5).mean()) if tp_s.sum() else None
    print(f"unseen-value candidates {pu.sum()} of {pc.sum()} | AUC unseen {auc_unseen and round(auc_unseen, 4)} | true candidates dropped at honest cut-off: unseen {loss_unseen} seen {loss_seen}")
    print("primary: AUC", auc and round(auc, 4), "| guard ceiling (all candidate FPs removed)", ceil)
    print("HONEST", op, "fold thr", picked); print("oracle at bar (optimistic)", V.pick(curve, 0.1, 0.3))
    for c in curve[::5]: print("  ", c)
    per_set = {}
    for s in D.DEV:
        idx = np.array([i for i, d in enumerate(docs) if d["set"] == s]); sd, sr = sub(idx); m = np.isin(g, idx)
        b = D.apply(sd, sr, np.ones(len(sr)) * 2, 0.5); h = D.apply(sd, sr, honest[m], 0.5)
        per_set[s] = {"base": {k: b[k] for k in KEYS}, "after": {k: h[k] for k in KEYS},
                      "fp_removed": round(1 - h["fp_spans"] / max(1, b["fp_spans"]), 4),
                      "d_lost": round(100 * (b["direct_recall50"] - h["direct_recall50"]), 3) if b["direct_recall50"] is not None else None,
                      "i_lost": round(100 * (b["indirect_recall50"] - h["indirect_recall50"]), 3) if b["indirect_recall50"] is not None else None}
        print(f"  {s:28s} fp_removed {per_set[s]['fp_removed']:.3f} d_lost {per_set[s]['d_lost']} i_lost {per_set[s]['i_lost']} "
              f"FP/1k {b['fp_per_1k_chars']}->{h['fp_per_1k_chars']} spanP {b['span_precision']}->{h['span_precision']}")
    if a.save_oof: np.save(a.save_oof, oof)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=D.ROOT).stdout.strip()
    rec = {"exp": "EXP-001", "hyp": "H1", "protocol": "v2", "tag": a.tag, "commit": commit, "mode": "standard", "model": a.model, "split": a.split,
           "policy": a.policy, "guard": "v3" if not a.noguard else False, "nameguard": a.nameguard, "nolex": a.nolex, "auc_unseen": auc_unseen and round(auc_unseen, 4), "n_unseen_cand": int(pu.sum()), "true_cand_dropped_unseen": loss_unseen, "true_cand_dropped_seen": loss_seen, "gretel_w": a.gretel_w, "primary_sets": D.PRIMARY, "n_docs": len(docs), "n_findings": len(R),
           "n_candidates": int(cand.sum()), "auc_primary": auc and round(auc, 4), "guard_ceiling_fp_removed": ceil,
           "base_primary": {k: base[k] for k in KEYS}, "after_primary": {k: hm[k] for k in KEYS}, "honest": op, "fold_thr": picked,
           "oracle_at_bar": V.pick(curve, 0.1, 0.3), "curve_primary": curve, "per_set": per_set, "secs": round(time.time() - t0)}
    with open(os.path.join(D.ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    main()

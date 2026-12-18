"""Label-agnostic redaction scoring. For redaction, what matters is whether the characters got covered.
Entity recall@50: gold span counts as caught if >=50% of its chars are covered by predictions.
Entity recall@90 (strict): >=90% covered.  Char precision: share of predicted chars inside any gold span."""
import numpy as np

def _coarse(label):
    try:
        from redactd.coarse import COARSE
        return COARSE.get(label)
    except Exception:
        return None

def merged(preds, n):
    """Predicted spans as rendered: overlapping/adjacent predictions joined into one redaction."""
    out = []
    for s, e, *rest in sorted((max(0, p[0]), min(n, p[1]), *p[2:]) for p in preds if p[1] > p[0]):
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out

def score_doc(text, gold, preds):
    mask = np.zeros(len(text) + 1, bool)
    for s, e, *_ in preds: mask[max(0, s):min(len(text), e)] = True
    gmask = np.zeros(len(text) + 1, bool)
    for g in gold: gmask[g["start"]:g["end"]] = True
    res = {"pred_chars": int(mask.sum()), "tp_chars": int((mask & gmask).sum()), "gold_chars": int(gmask.sum()), "chars": len(text), "docs": 1}
    missed = {"direct": 0, "indirect": 0}
    for g in gold:
        cov = mask[g["start"]:g["end"]].mean()
        k = g["tier"]
        res[f"{k}_n"] = res.get(f"{k}_n", 0) + 1
        res[f"{k}_r50"] = res.get(f"{k}_r50", 0) + (cov >= 0.5)
        res[f"{k}_r90"] = res.get(f"{k}_r90", 0) + (cov >= 0.9)
        missed[k] += cov < 0.5
        want = _coarse(g.get("label"))
        if cov >= 0.5 and want:            # type accuracy: label of the prediction covering most of the entity
            best, bt = 0, None
            for s, e, *rest in preds:
                o = min(e, g["end"]) - max(s, g["start"])
                if o > best and rest: best, bt = o, rest[0]
            res["type_n"] = res.get("type_n", 0) + 1; res["type_ok"] = res.get("type_ok", 0) + (bt == want)
    spans = merged(preds, len(text))
    res["span_n"] = len(spans)
    res["span_tp"] = sum(1 for s, e in spans if gmask[s:e].any())
    if res.get("direct_n"): res["docs_with_direct"] = 1; res["docs_direct_clean"] = int(missed["direct"] == 0)
    if gold: res["docs_with_gold"] = 1; res["docs_all_clean"] = int(missed["direct"] + missed["indirect"] == 0)
    return res

def aggregate(per_doc):
    tot = {}
    for r in per_doc:
        for k, v in r.items(): tot[k] = tot.get(k, 0) + v
    out = {}
    for k in ("direct", "indirect"):
        n = tot.get(f"{k}_n", 0)
        out[f"{k}_recall50"] = round(tot.get(f"{k}_r50", 0) / n, 4) if n else None
        out[f"{k}_recall90"] = round(tot.get(f"{k}_r90", 0) / n, 4) if n else None
        out[f"{k}_n"] = n
    out["char_precision"] = round(tot["tp_chars"] / tot["pred_chars"], 4) if tot.get("pred_chars") else None
    out["char_recall"] = round(tot["tp_chars"] / tot["gold_chars"], 4) if tot.get("gold_chars") else None
    p, r = out["char_precision"] or 0, out["char_recall"] or 0
    out["char_f1"] = round(2 * p * r / (p + r), 4) if p + r else None
    out["char_f2"] = round(5 * p * r / (4 * p + r), 4) if p + r else None          # recall weighted 2x
    out["over_redaction"] = round(tot["pred_chars"] / tot["gold_chars"], 3) if tot.get("gold_chars") else None
    if "span_n" in tot:
        out["span_precision"] = round(tot["span_tp"] / tot["span_n"], 4) if tot["span_n"] else None
        out["fp_spans"] = tot["span_n"] - tot["span_tp"]
        out["fp_per_1k_chars"] = round(1000 * out["fp_spans"] / tot["chars"], 3) if tot.get("chars") else None
        out["doc_direct_recall"] = round(tot.get("docs_direct_clean", 0) / tot["docs_with_direct"], 4) if tot.get("docs_with_direct") else None
        out["doc_all_recall"] = round(tot.get("docs_all_clean", 0) / tot["docs_with_gold"], 4) if tot.get("docs_with_gold") else None
        out["type_accuracy"] = round(tot.get("type_ok", 0) / tot["type_n"], 4) if tot.get("type_n") else None
    return out

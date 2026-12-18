"""Label-agnostic redaction scoring. For redaction, what matters is whether the characters got covered.
Entity recall@50: gold span counts as caught if >=50% of its chars are covered by predictions.
Entity recall@90 (strict): >=90% covered.  Char precision: share of predicted chars inside any gold span.
All-mentions entity recall (TAB-style ER, Pilán et al. 2022): gold mentions are grouped by exact string within a
document (a lower bound: no co-reference across surface forms); an entity counts as protected only if EVERY mention
is >=50% covered. Tier of a group = direct if any of its mentions is direct.
Per-document-type breakdown: aggregate_by(per_doc, doc_types)."""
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
    groups = {}
    for g in gold: groups.setdefault(text[g["start"]:g["end"]], []).append(g)
    for ms in groups.values():
        k = "direct" if any(g["tier"] == "direct" for g in ms) else "indirect"
        res[f"ent_{k}_n"] = res.get(f"ent_{k}_n", 0) + 1
        res[f"ent_{k}_ok"] = res.get(f"ent_{k}_ok", 0) + all(mask[g["start"]:g["end"]].mean() >= 0.5 for g in ms)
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
        en = tot.get(f"ent_{k}_n", 0)
        out[f"{k}_entity_recall_all"] = round(tot.get(f"ent_{k}_ok", 0) / en, 4) if en else None
        out[f"{k}_entities"] = en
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

def aggregate_by(per_doc, keys):
    """Aggregate per group: keys[i] is the group (e.g. the row's doc_type) of per_doc[i]. Returns {group: aggregate}."""
    groups = {}
    for r, k in zip(per_doc, keys): groups.setdefault(k if k is not None else "?", []).append(r)
    return {k: {"docs": len(v), **aggregate(v)} for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))}

def doc_type(row):
    """The row's document type: doc_type, else the source's document type stored in domain (Gretel), else '?'."""
    return row.get("doc_type") or row.get("domain") or "?"

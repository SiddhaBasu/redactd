"""H4 evaluation on DEV sets (dev_payments_struct primary; all other dev sets as regression). Numbers only.
Configs (B13): M0 baseline, M1 mask (vocab), M1b mask (>=2 uses), M2 roles only, M3 mask+roles, M3k mask+roles+institution_ids=keep.
Each scored against ALL gold and PARTY-ONLY gold (payments set), with leak search (gold direct values still in the
rendered output), party/institution recall, institution spans redacted, type accuracy, per doc type.

    python research/h4/run_h4.py [--sets ...] [--configs M0,M1,...] [--out research/evals/h4_dev.json]
"""
from __future__ import annotations
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "research/h1")); sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
from post_h4 import finalize_h4, H4
from score import score_doc, aggregate
from redactd.post import Options
from redactd.vault import redact, leak_check

CONFIGS = {"M0": H4(), "M1": H4(mask=True), "M1b": H4(mask=True, variant="uses2"), "M2": H4(roles=True),
           "M3": H4(mask=True, roles=True), "M3k": H4(mask=True, roles=True, institution_ids="keep")}
KEYS = ("direct_recall50", "direct_recall90", "indirect_recall50", "indirect_recall90", "direct_entity_recall_all", "doc_direct_recall",
        "char_precision", "span_precision", "fp_per_1k_chars", "type_accuracy", "fp_spans", "direct_n", "indirect_n")

from redactd.post import finalize as product_finalize, Span
sys.path.insert(0, os.path.join(ROOT, "research/h4b"))
from fields import field_spans
FIELD_CFGS = {"F": ("all", False), "F-nacha": ("nacha", False), "F-edi": ("edi", False),
              "F2": ("all", True), "F2-nacha": ("nacha", True), "F2-edi": ("edi", True)}

def _doc(args):
    row, sp, cfgs = args
    t = row["text"]; out = {}
    direct = sorted({t[g["start"]:g["end"]] for g in row["spans"] if g["tier"] == "direct"})
    for name in cfgs:
        if name in FIELD_CFGS:                                                           # H4b: PROD + field typing (EXP-004)
            which, ruled = FIELD_CFGS[name]
            src = "rules" if ruled else "structure"   # F2*: rule-backed (type wins in merge, exempt from model-only shape checks)
            extra = [Span(a_, b_, ty, src, None, lab, ["typed by its field position"], [src, "structure"] if ruled else ["structure"])
                     for a_, b_, ty, lab in field_spans(t, which)]
            fin = product_finalize(t, list(sp) + extra, Options())
        elif name == "PROD": fin = product_finalize(t, sp, Options())                       # frozen product wiring (redactd/post.py)
        elif name == "PRODk": fin = product_finalize(t, sp, Options(institution_ids="keep"))
        else: fin = finalize_h4(t, sp, Options(structure=False), CONFIGS[name])
        preds = [(s.start, s.end, s.type) for s in fin]
        red, vault = redact(t, preds)
        r = {"all": score_doc(t, row["spans"], preds), "leaks": sum(1 for v in direct if len(v.strip()) >= 2 and v in red),
             "leak_check": len(leak_check(red, vault)), "direct_values": len(direct)}
        if any("role" in g for g in row["spans"]):
            r["party_only"] = score_doc(t, [g for g in row["spans"] if g.get("role") == "party"], preds)
            r["inst"] = score_doc(t, [g for g in row["spans"] if g.get("role") == "institution"], preds)
        out[name] = r
    return out

def main():
    import data as D
    ap = argparse.ArgumentParser(); ap.add_argument("--sets", nargs="*", default=["dev_payments_struct"] + [s for s in D.DEV if s != "dev_payments_struct"])
    ap.add_argument("--configs", default="M0,M1,M1b,M2,M3,M3k"); ap.add_argument("--out", default=""); ap.add_argument("--tag", default="")
    ap.add_argument("--exp", default="EXP-003")
    a = ap.parse_args(); cfgs = a.configs.split(","); t0 = time.time(); rep = {}
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for s in a.sets:
            pairs = [(r, [x for x in sp if x.source in ("rules", "distilled")]) for r, sp in D.raw_spans(s)]
            res = list(ex.map(_doc, [(r, sp, cfgs) for r, sp in pairs], chunksize=4))
            rep[s] = {}
            for c in cfgs:
                x = {"all": aggregate([d[c]["all"] for d in res]), "leaks": sum(d[c]["leaks"] for d in res),
                     "direct_values": sum(d[c]["direct_values"] for d in res), "leak_check": sum(d[c]["leak_check"] for d in res)}
                if "party_only" in res[0][c]:
                    x["party_only"] = aggregate([d[c]["party_only"] for d in res]); x["institution"] = aggregate([d[c]["inst"] for d in res])
                    bt = collections.defaultdict(list)
                    for (r, _), d in zip(pairs, res): bt[r.get("doc_type", "?")].append(d[c]["all"])
                    x["by_doc_type"] = {k: {kk: aggregate(v)[kk] for kk in ("direct_recall50", "fp_per_1k_chars", "span_precision", "direct_n")} for k, v in sorted(bt.items())}
                rep[s][c] = x
                A = x["all"]; line = (f"{s:26s} {c:4s} all: d50 {A['direct_recall50']} d90 {A['direct_recall90']} i50 {A['indirect_recall50']} docD {A['doc_direct_recall']} "
                                      f"spanP {A['span_precision']} FP/1k {A['fp_per_1k_chars']} type {A['type_accuracy']} leaks {x['leaks']}/{x['direct_values']}")
                if "party_only" in x:
                    P = x["party_only"]; I = x["institution"]
                    line += (f" | party-only: d50 {P['direct_recall50']} d90 {P['direct_recall90']} spanP {P['span_precision']} FP/1k {P['fp_per_1k_chars']}"
                             f" | inst d50 {I['direct_recall50']}")
                print(line, flush=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    rec = {"exp": a.exp, "hyp": "H4b" if a.exp == "EXP-004" else "H4", "tag": a.tag, "commit": commit, "mode": "standard", "configs": cfgs, "secs": round(time.time() - t0),
           "sets": {s: {c: {"all": {k: v["all"][k] for k in KEYS}, "leaks": v["leaks"], "direct_values": v["direct_values"], "leak_check": v["leak_check"],
                            **({"party_only": {k: v["party_only"][k] for k in KEYS}, "institution": {k: v["institution"][k] for k in KEYS}, "by_doc_type": v["by_doc_type"]} if "party_only" in v else {})}
                        for c, v in cs.items()} for s, cs in rep.items()}}
    with open(os.path.join(ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")
    if a.out: json.dump(rec, open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()

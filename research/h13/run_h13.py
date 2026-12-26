"""H13-a (EXP-005) arms on DEV sets. Numbers only.

Model findings come from the live Standard pipeline (research/h13/cache_models.py); rules and finalize run here, so an
arm changes only the code under test. Scoring = bench/score.py (same as bench/report.py's `score` block).

Arms (pre-registered in research/experiments/EXP-005.md):
  A0 baseline: shipped rules and name variants, new H13 rules disabled, new variant code disabled
  A1 rules only: obfuscated email (one span), wrap-tolerant SSN / card, UK NINO, spaced phone
  A2 name variants only: "Last, First" reorder + dotted initials
  A3 nickname prefix propagation only
  A4 all of A1 + A2 + A3

    python research/h13/run_h13.py [--arms A0,A1,...] [--sets ...] [--out research/evals/h13_dev.json] [--forms]
"""
from __future__ import annotations
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "bench"), os.path.join(ROOT, "research/h1")]
from score import score_doc, aggregate

SETS = ["dev_work_hard", "dev_finance_hard", "dev_work", "dev_finance_v2", "eval_gretel_fin", "eval_nemotron_fin"]
ARMS = {"A0": set(), "A1": {"rules"}, "A2": {"variants"}, "A3": {"nicknames"}, "A4": {"rules", "variants", "nicknames"}}
KEYS = ("direct_recall50", "direct_recall90", "doc_direct_recall", "indirect_recall50", "char_precision", "span_precision",
        "fp_per_1k_chars", "type_accuracy", "direct_n")

def configure(features):
    """Switch the H13 code paths in this process (product code holds all of them; an arm disables the rest)."""
    from redactd import rules, post
    allc = getattr(rules, "COMPILED_ALL", rules.COMPILED); ids = getattr(rules, "H13_RULE_IDS", frozenset())
    rules.COMPILED = [c for c in allc if c[0] not in ids or "rules" in features]
    post.H13_VARIANTS = "variants" in features
    post.H13_NICKNAMES = "nicknames" in features

_ARM = None
def _doc(args):
    global _ARM
    arm, text, gold, raw = args
    if _ARM != arm: configure(ARMS[arm]); _ARM = arm
    from redactd import rules
    from redactd.post import Span, Options, finalize
    from redactd.vault import redact, leak_check
    sp = [Span(s, e, t, "rules", None, rid, [rules.WHY[rid]], ["rules"]) for s, e, t, rid in rules.detect_detailed(text)]
    sp += [Span(s, e, t, src, sc, lab, [], [src]) for s, e, t, src, sc, lab in raw]
    fin = finalize(text, sp, Options())
    preds = [(s.start, s.end, s.type) for s in fin]
    red, vault = redact(text, preds)
    direct = sorted({text[g["start"]:g["end"]] for g in gold if g["tier"] == "direct"})
    # per-form misses: which gold direct spans are < 50% / < 90% covered (counts by label only)
    cov = bytearray(len(text))
    for a, b, _ in preds: cov[a:b] = b"\x01" * (b - a)
    miss = []
    for g in gold:
        if g["tier"] != "direct": continue
        n = g["end"] - g["start"]; c = sum(cov[g["start"]:g["end"]])
        if 2 * c < n: miss.append((g["label"], 50))
        elif 10 * c < 9 * n: miss.append((g["label"], 90))
    return {"score": score_doc(text, gold, preds), "leaks": sum(1 for v in direct if len(v.strip()) >= 2 and v in red),
            "leak_check": len(leak_check(red, vault)), "miss": miss}

def main():
    import data as D
    ap = argparse.ArgumentParser(); ap.add_argument("--arms", default=",".join(ARMS)); ap.add_argument("--sets", nargs="*", default=SETS)
    ap.add_argument("--out", default=""); ap.add_argument("--tag", default=""); ap.add_argument("--forms", action="store_true")
    a = ap.parse_args(); arms = a.arms.split(","); rep = {}; t0 = time.time()
    for s in a.sets:
        rows = D.load_rows(s); raws = [json.loads(l) for l in open(f"{ROOT}/bench/out/raw_h13_{s}.jsonl")]
        assert [x["id"] for x in raws] == [r["id"] for r in rows], f"stale cache for {s}: re-run research/h13/cache_models.py"
        rep[s] = {}
        for arm in arms:
            with ProcessPoolExecutor(os.cpu_count()) as ex:
                res = list(ex.map(_doc, [(arm, r["text"], r["spans"], x["raw"]) for r, x in zip(rows, raws)], chunksize=4))
            A = aggregate([d["score"] for d in res]); forms = collections.Counter()
            for d in res:
                for lab, lvl in d["miss"]: forms[f"{lab}@{lvl}"] += 1
            rep[s][arm] = {"all": {k: A.get(k) for k in KEYS}, "leaks": sum(d["leaks"] for d in res), "leak_check": sum(d["leak_check"] for d in res),
                           "miss_by_label": dict(sorted(forms.items()))}
            print(f"{s:20s} {arm}: docD {A['doc_direct_recall']} d50 {A['direct_recall50']} d90 {A['direct_recall90']} FP/1k {A['fp_per_1k_chars']} "
                  f"spanP {A['span_precision']} leaks {rep[s][arm]['leaks']} lc {rep[s][arm]['leak_check']}", flush=True)
            if a.forms: print("   ", dict(forms.most_common(12)))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    rec = {"exp": "EXP-005", "hyp": "H13", "tag": a.tag, "commit": commit, "mode": "standard", "arms": arms, "secs": round(time.time() - t0), "sets": rep}
    with open(os.path.join(ROOT, "research/results.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")
    if a.out: json.dump(rec, open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()

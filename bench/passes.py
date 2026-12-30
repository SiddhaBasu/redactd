"""Extra-pass experiments (R1-R3 in research/LEDGER.md): can looking at a document twice catch what one look misses?

    python bench/passes.py [--limit 80]        dev sets only; prints counts, never document text

Each variant keeps the text the same length, so its findings line up with the original:
  lines  every line on its own (short context)
  case   ALL-CAPS and all-lowercase words put in Title case
  mask   values already found are blanked out, so the model looks at what is left
"""
import argparse, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
os.environ.setdefault("REDACTD_STANDARD", "distilled"); os.environ.setdefault("DISTILLED_DIR", f"{ROOT}/browser/models/redactd-small"); os.environ.setdefault("OPENMED_DIR", "")
from score import score_doc, aggregate
from gold_policy import excluded
from redactd.pipeline import Pipeline

DEV = ["dev_work", "dev_work_hard", "dev_finance_v2", "dev_finance_hard", "dev_nemotron_med", "dev_nemotron_fin_structured", "eval_nemotron_fin", "eval_gretel_fin"]
P = Pipeline.from_env(threads=int(os.environ.get("THREADS", 1)))
spans = lambda t: [(s.start, s.end, s.type) for s in P.detect(t, "standard")[0]]

def lines(text, base):
    out, at = [], 0
    for ln in text.split("\n"):
        if len(ln.strip()) > 3: out += [(a + at, b + at, k) for a, b, k in spans(ln)]
        at += len(ln) + 1
    return out
def case(text, base):
    t = re.sub(r"\b([A-Z]{3,}|[a-z]{3,})\b", lambda m: m.group().capitalize(), text)
    return [x for x in spans(t) if x[2] == "NAME"] if t != text else []
def mask(text, base):
    chars = list(text)
    for a, b, _ in base: chars[a:b] = "_" * (b - a)
    return [x for x in spans("".join(chars)) if text[x[0]:x[1]].strip("_ ") and "_" not in "".join(chars[x[0]:x[1]])]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=80); a = ap.parse_args()
    variants = {"lines": lines, "case": case, "mask": mask}
    docs = {k: [] for k in ["base", *variants]}; secs = dict.fromkeys(docs, 0.0)
    for name in DEV:
        for line in open(f"{ROOT}/data/eval/{name}.jsonl").readlines()[:a.limit]:
            r = json.loads(line); text = r["text"]
            gold = [g for g in r["spans"] if not excluded(text[g["start"]:g["end"]], g["label"])]
            t = time.time(); base = spans(text); secs["base"] += time.time() - t
            docs["base"].append(score_doc(text, gold, base))
            for k, f in variants.items():
                t = time.time(); extra = f(text, base); secs[k] += time.time() - t
                docs[k].append(score_doc(text, gold, base + [x for x in extra if not excluded(text[x[0]:x[1]], x[2])]))
    for k, v in docs.items():
        m = aggregate(v)
        miss = {t: round(m[f"{t}_n"] * (1 - m[f"{t}_recall50"])) for t in ("direct", "indirect")}
        print(f"{k:6} missed direct {miss['direct']:4}/{m['direct_n']}  missed indirect {miss['indirect']:4}/{m['indirect_n']}  false spans {m['fp_spans']:5}  extra seconds {secs[k]:.0f}")

if __name__ == "__main__":
    main()

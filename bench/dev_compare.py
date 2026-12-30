"""Score one model folder on the dev sets, as the product runs it (Standard), without and with the second look.

    python bench/dev_compare.py <model dir with onnx/model_quantized.onnx>

Prints counts only, never document text. Held-out sets are not touched.
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import json
from score import score_doc, aggregate
from gold_policy import excluded
from passes import DEV

# the model in the app today, measured with this script's method (research/LEDGER.md, R4/R5)
CURRENT = {False: (15, 36, 61, 11454), True: (12, 21, 42, 11574)}

def run(args):
    model, look, name = args
    os.environ.update(REDACTD_STANDARD="distilled", DISTILLED_DIR=model, OPENMED_DIR="")
    import redactd.pipeline as P
    P.SECOND_LOOK_MAX = 100_000 if look else 0
    pl = P.Pipeline.from_env(threads=1); docs = []
    for line in open(f"{ROOT}/data/eval/{name}.jsonl"):
        r = json.loads(line); text = r["text"]
        gold = [g for g in r["spans"] if not excluded(text[g["start"]:g["end"]], g["label"])]
        docs.append(score_doc(text, gold, [(s.start, s.end, s.type) for s in pl.detect(text, "standard")[0]]))
    return docs

def main():
    model = os.path.abspath(sys.argv[1])
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for look in (False, True):
            m = aggregate([d for docs in ex.map(run, [(model, look, n) for n in DEV]) for d in docs])
            miss = lambda t, at: round(m[f"{t}_n"] * (1 - m[f"{t}_recall{at}"]))
            got = (miss("direct", 50), miss("direct", 90), miss("indirect", 50), m["fp_spans"])
            print(f"second look {'on ' if look else 'off'}  (this model | app today)")
            for label, a, b in zip(("names and IDs missed", "names and IDs not 90% covered", "other details missed", "false alarms"), got, CURRENT[look]):
                print(f"  {label:32} {a:6} | {b}")

if __name__ == "__main__":
    main()

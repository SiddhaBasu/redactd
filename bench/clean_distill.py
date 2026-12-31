"""R4: the student learns the teacher's mistakes. Rewrite the distillation labels so it sees fewer of them.

    python bench/clean_distill.py        data/processed/train_distill.jsonl -> train_distill_clean.jsonl

A finding the teacher ensemble made that no gold label touches is a likely false alarm:
  * Nemotron labels every category, so such a finding of a context type (demographic, organisation, secret, address,
    date) is turned into plain text;
  * Gretel labels no demographics and only some dates and places, so there only a finding made of ordinary lowercase
    words (no digit, no capital) is turned into plain text.
Names, contacts and numbers-based identifiers are never removed. Rule-shaped values (with digits) are kept in Gretel.

R5: gold does not label every mention, so R4 also removed real ones (job titles most of all: the student missed
occupations 44/136 against 12/136). A demographic finding is now kept when gold labels the same words as demographic
at least KNOWN times anywhere in the training data. The lexicon comes from training gold only, never from a dev set.

R7: models trained on the R4/R5 data lost health details (conditions and the like are demographic) and failed the CI
gate on clinical notes. Two repairs, chosen with --mode:
    health   documents from health domains are left exactly as the teacher labelled them
    nodemo   no demographic finding is removed from any document
    python bench/clean_distill.py --mode health    -> train_distill_health.jsonl
"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from gold_policy import excluded
from taxonomy import tier
from redactd.coarse import COARSE
CONTEXT = {"DEMOGRAPHIC", "ORG", "SECRET", "ADDRESS", "DATE"}
HEALTH = {"Healthcare", "Pharmaceuticals", "Biotechnology"}
KNOWN = 3

def gold_spans():
    gold = {}
    for line in open(f"{ROOT}/data/processed/train_nemotron.jsonl"):
        r = json.loads(line); gold[r["id"]] = [(g["start"], g["end"]) for g in r["spans"] if g["label"] in COARSE and not excluded(r["text"][g["start"]:g["end"]], g["label"])]
    import pandas as pd
    for i, r in enumerate(pd.read_parquet(f"{ROOT}/data/raw/gretel_fin_English_train.parquet").itertuples()):
        gold[f"gftrain{i}"] = [(g["start"], g["end"]) for g in json.loads(r.pii_spans) if tier(g["label"])]
    return gold

def known_demographics(gold):
    """Words that gold calls demographic KNOWN or more times."""
    n = collections.Counter()
    for line in open(f"{ROOT}/data/processed/train_nemotron.jsonl"):
        r = json.loads(line)
        n.update(r["text"][g["start"]:g["end"]].lower() for g in r["spans"] if COARSE.get(g["label"]) == "DEMOGRAPHIC")
    return {v for v, c in n.items() if c >= KNOWN}

def health_ids():
    return {r["id"] for r in map(json.loads, open(f"{ROOT}/data/processed/train_nemotron.jsonl")) if r["domain"] in HEALTH}

def main():
    mode = sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "clean"
    assert mode in ("clean", "health", "nodemo"), mode
    skip = health_ids() if mode == "health" else set()
    context = CONTEXT - {"DEMOGRAPHIC"} if mode == "nodemo" else CONTEXT
    gold = gold_spans(); known = known_demographics(gold); removed = collections.Counter(); kept = 0
    with open(f"{ROOT}/data/processed/train_distill_{mode}.jsonl", "w") as out:
        for line in open(f"{ROOT}/data/processed/train_distill.jsonl"):
            r = json.loads(line); g = None if r["id"] in skip else gold.get(r["id"]); spans = []
            for a, b, kind in r["spans"]:
                value = r["text"][a:b]
                lone = g is not None and kind in context and not any(a < y and b > x for x, y in g)
                if lone and kind == "DEMOGRAPHIC" and value.lower() in known: lone = False
                ordinary = bool(re.fullmatch(r"[a-z][a-z '\-/]*", value))
                if lone and (r["source"] != "gretel_fin" or ordinary): removed[kind] += 1
                else: spans.append([a, b, kind]); kept += 1
            out.write(json.dumps({**r, "spans": spans}, ensure_ascii=False) + "\n")
    print("kept", kept, "removed", dict(removed))

if __name__ == "__main__":
    main()

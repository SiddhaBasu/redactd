"""R4: the student learns the teacher's mistakes. Rewrite the distillation labels so it sees fewer of them.

    python bench/clean_distill.py        data/processed/train_distill.jsonl -> train_distill_clean.jsonl

A finding the teacher ensemble made that no gold label touches is a likely false alarm:
  * Nemotron labels every category, so such a finding of a context type (demographic, organisation, secret, address,
    date) is turned into plain text;
  * Gretel labels no demographics and only some dates and places, so there only a finding made of ordinary lowercase
    words (no digit, no capital) is turned into plain text.
Names, contacts and numbers-based identifiers are never removed. Rule-shaped values (with digits) are kept in Gretel.
"""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from gold_policy import excluded
from taxonomy import tier
from redactd.coarse import COARSE
CONTEXT = {"DEMOGRAPHIC", "ORG", "SECRET", "ADDRESS", "DATE"}

def gold_spans():
    gold = {}
    for line in open(f"{ROOT}/data/processed/train_nemotron.jsonl"):
        r = json.loads(line); gold[r["id"]] = [(g["start"], g["end"]) for g in r["spans"] if g["label"] in COARSE and not excluded(r["text"][g["start"]:g["end"]], g["label"])]
    import pandas as pd
    for i, r in enumerate(pd.read_parquet(f"{ROOT}/data/raw/gretel_fin_English_train.parquet").itertuples()):
        gold[f"gftrain{i}"] = [(g["start"], g["end"]) for g in json.loads(r.pii_spans) if tier(g["label"])]
    return gold

def main():
    gold = gold_spans(); removed = collections.Counter(); kept = 0
    with open(f"{ROOT}/data/processed/train_distill_clean.jsonl", "w") as out:
        for line in open(f"{ROOT}/data/processed/train_distill.jsonl"):
            r = json.loads(line); g = gold.get(r["id"]); spans = []
            for a, b, kind in r["spans"]:
                value = r["text"][a:b]
                lone = g is not None and kind in CONTEXT and not any(a < y and b > x for x, y in g)
                ordinary = bool(re.fullmatch(r"[a-z][a-z '\-/]*", value))
                if lone and (r["source"] != "gretel_fin" or ordinary): removed[kind] += 1
                else: spans.append([a, b, kind]); kept += 1
            out.write(json.dumps({**r, "spans": spans}, ensure_ascii=False) + "\n")
    print("kept", kept, "removed", dict(removed))

if __name__ == "__main__":
    main()

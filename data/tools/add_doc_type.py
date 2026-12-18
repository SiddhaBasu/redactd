"""Backfill a `doc_type` field on every eval row that lacks one (metadata only; never reads or prints document text).

    python data/tools/add_doc_type.py

  * Gretel finance sets (eval_gretel_fin, eval_gretel_fin_holdout, eval_fin_holdout2): the source `document_type`
    was stored in `domain` by bench/make_eval_sets.py / make_holdout.py -> copied to doc_type.
  * eval_adversarial: doc_type = its `template` name.
  * eval_nemotron_fin: `document_type` looked up by uid in nvidia/Nemotron-PII (test split) through the Hugging Face
    datasets-server filter API (only the uid and document_type fields are kept).
Rows already carrying doc_type are left unchanged. Text and spans are not touched; row order is kept.
"""
import json, os, sys, time, urllib.parse, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
E = os.path.join(ROOT, "data", "eval")

def nemotron_types(uids):
    out = {}
    for i in range(0, len(uids), 20):
        chunk = uids[i:i + 20]; where = " OR ".join(f"\"uid\"='{u}'" for u in chunk)
        url = ("https://datasets-server.huggingface.co/filter?dataset=nvidia/Nemotron-PII&config=default&split=test&where="
               + urllib.parse.quote(where) + f"&offset=0&length={len(chunk)}")
        for attempt in range(4):
            try:
                d = json.load(urllib.request.urlopen(url, timeout=60)); break
            except Exception:
                time.sleep(2 ** attempt)
        else: raise SystemExit("datasets-server unreachable")
        for r in d["rows"]: out[r["row"]["uid"]] = r["row"]["document_type"]
    return out

def rewrite(name, fn):
    p = os.path.join(E, name + ".jsonl"); rows = [json.loads(l) for l in open(p)]; before = sum("doc_type" in r for r in rows)
    fn(rows)
    with open(p, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{name}: {len(rows)} rows, doc_type {before} -> {sum('doc_type' in r for r in rows)}, {len({r.get('doc_type') for r in rows})} distinct")

def from_domain(rows):
    for r in rows: r.setdefault("doc_type", r["domain"])
def from_template(rows):
    for r in rows: r.setdefault("doc_type", r["template"])
def from_nemotron(rows):
    m = nemotron_types([r["id"] for r in rows if "doc_type" not in r])
    for r in rows:
        if "doc_type" not in r and r["id"] in m: r["doc_type"] = m[r["id"]]

def reorder(rows):  # keep doc_type before text like the other sets
    for i, r in enumerate(rows):
        rows[i] = {k: r[k] for k in [k for k in r if k not in ("text", "spans")] + ["text", "spans"]}

if __name__ == "__main__":
    for n in sys.argv[1:] or ["eval_gretel_fin", "eval_gretel_fin_holdout", "eval_fin_holdout2", "eval_adversarial", "eval_nemotron_fin"]:
        fn = {"eval_adversarial": from_template, "eval_nemotron_fin": from_nemotron}.get(n, from_domain)
        rewrite(n, lambda rows: (fn(rows), reorder(rows)))

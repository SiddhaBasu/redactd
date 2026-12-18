"""Make document ids unique in a DEV eval set: the 2nd, 3rd ... row with an already-seen id gets "__dupN" appended.
Text, spans, other fields and line order are unchanged. Prints counts only.

    python data/tools/dedupe_ids.py eval_nemotron_fin dev_nemotron_fin_structured
"""
import json, os, sys
E = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "eval")
for name in sys.argv[1:]:
    p = os.path.join(E, name + ".jsonl"); rows = [json.loads(l) for l in open(p)]; seen = {}; changed = same_text = 0; first = {}
    for r in rows:
        i = r["id"]
        if i in seen:
            seen[i] += 1; same_text += r["text"] == first[i]; r["id"] = f"{i}__dup{seen[i] - 1}"; changed += 1
        else: seen[i] = 1; first[i] = r["text"]
    assert len({r["id"] for r in rows}) == len(rows)
    with open(p, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{name}: {len(rows)} rows, {changed} ids renamed ({same_text} of them identical text to the first occurrence)")

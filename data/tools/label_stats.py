"""Label / tier / document-type counts for eval sets (numbers only, no text). Markdown to stdout.

    python data/tools/label_stats.py data/eval/dev_work.jsonl [...]
"""
import collections, json, os, sys
for p in sys.argv[1:]:
    rows = [json.loads(l) for l in open(p)]
    dt = collections.Counter(r.get("doc_type", "?") for r in rows)
    lab = collections.Counter((s["tier"], s["label"]) for r in rows for s in r["spans"])
    tiers = collections.Counter(s["tier"] for r in rows for s in r["spans"])
    chars = sum(len(r["text"]) for r in rows)
    print(f"### {os.path.basename(p)}\n\n{len(rows)} docs, {chars:,} chars (mean {chars // max(1, len(rows)):,}), "
          f"{sum(tiers.values())} gold spans: {tiers['direct']} direct, {tiers['indirect']} indirect\n")
    print("| doc_type | docs |\n|---|---:|"); [print(f"| {k} | {v} |") for k, v in sorted(dt.items())]
    print("\n| tier | label | spans |\n|---|---|---:|"); [print(f"| {t} | {l} | {v} |") for (t, l), v in sorted(lab.items())]
    print()

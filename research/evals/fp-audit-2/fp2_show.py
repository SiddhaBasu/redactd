import sys, json
sys.path.insert(0, 'research/h1')
s = sys.argv[1]; P = sys.argv[2] if len(sys.argv)>2 else ""; A = "research/evals/fp-audit-2"
rows = [json.loads(l) for l in open(f"data/eval/{s}.jsonl")]
for k, f in enumerate(json.load(open(f"{A}/{P}sample_{s}.json"))):
    t = rows[f["di"]]["text"]; a, b = f["start"], f["end"]
    gold = [g for g in rows[f["di"]]["spans"] if abs(g["start"] - a) < 120]
    L = t[max(0, a - 45):a].replace("\n", "⏎"); R = t[b:b + 30].replace("\n", "⏎")
    gl = ",".join(sorted({g["label"] for g in gold}))
    print(f"{k:2d} {f['type'][:4]} {'G' if f['guard'] else '-'} {'+'.join(f['sources'])[:9]:9s} …{L}[[{t[a:b]}]]{R}…  gold~{gl[:40]}")

"""Python <-> TypeScript parity for the H4 structure scanner (structure.py vs structure.ts).

Runs both scanners on every DEV document (never held-out: research/h1/data.load_rows asserts the set is DEV), on
synthetic fixtures (incl. non-ASCII and astral characters) and on random fuzz strings, for both variants, and compares
fmt, mask and regions exactly after mapping the TS UTF-16 offsets to code points. Prints counts only, no text.

    python research/h4/parity_structure.py [--fuzz 3000]
"""
from __future__ import annotations
import argparse, json, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "research/h1"), HERE]
import structure as S  # noqa: E402

def u16_index(text):
    """code-point offset -> UTF-16 offset table (len+1 entries)."""
    out = [0]
    for ch in text: out.append(out[-1] + (2 if ord(ch) > 0xFFFF else 1))
    return out

FIXTURES = [
    '<?xml version="1.0"?><Document><CstmrCdtTrfInitn><PmtInf><Dbtr><Nm>Jane Doe</Nm></Dbtr><DbtrAgt><FinInstnId><BICFI>ABCDUS33</BICFI></FinInstnId></DbtrAgt></PmtInf></CstmrCdtTrfInitn></Document>',
    '<Dbtr><Nm>Zoë Ünal 😀 Ali</Nm></Dbtr><Cdtr><Nm>Ann</Nm></Cdtr><Amt Ccy="EUR">1</Amt><Ustrd>x</Ustrd>',
    '{"employee": {"name": "Jos\u00e9 \U0001F600", "account": "123"}, "employer": {"name": "Acme"}, "amount": 12.5, "items": [1, -2e3]}',
    "name,email,amount\nJane,j@x.io,1\nBo,b@x.io,2\nÅsa,a@x.io,3\n",
    "{1:F01ABCDUS33AXXX}{2:I103}{4:\n:20:REF\n:50K:/123\nJANE 😀 DOE\n:59:/456\nBOB\n:57A:ABCDGB22\n:86:?20x?32NAME?30BIC/ORDP/Al\n-}",
    "8=FIX.4.4\x019=12\x01448=AB12\x01452=3\x01448=ZZ\x01452=1\x01523=Q\x01803=5\x01",
    "UNA:+.? 'UNB+UNOC:3+X+Y'NAD+BY+++Jane ?'Doe'FII+BF+123:Jane Doe+BANKUS33'CTA+IC+:Bo'",
    "101 091000019 1234567891\n5200ACME\n622091000019123456789    0000001000ID1            JANE DOE              0\n9000001",
    "Form W-2 Wage\nEmployer's name: ACME\nEmployee’s name: Zoë\n",
    "<a><b>x</b><b>y</b><b>z</b></a>",
]

def fuzz(rng, n):
    alphabet = list("<>/?!=\"' \t\r\n{}[]:,;|-+._#0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'\x01^") + ["é", "Ü", "😀", "’", "\u0130", "ß"]
    tokens = ["<Dbtr>", "</Dbtr>", "<Nm>", "</Nm>", "<DbtrAgt>", "</DbtrAgt>", '"employee":', '"bank":', "{", "}", "8=FIX", "448=", "452=3",
              "\x01", ":50K:", ":59:", ":86:", "?32", "/ORDP/", "{1:", "{4:", "UNB+", "NAD+BK+", "FII+", "'", "101", "\n6", "W-2", "employer's", "payee,"]
    out = []
    for _ in range(n):
        k = rng.randint(1, 60); parts = []
        for _ in range(k): parts.append(rng.choice(tokens) if rng.random() < 0.4 else "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6))))
        out.append("".join(parts))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--fuzz", type=int, default=3000); ap.add_argument("--sets", nargs="*", default=None)
    a = ap.parse_args()
    import data as D        # research/h1/data.py (DEV only)
    from redactd import rules
    docs = []   # (origin, text, rule_spans)
    for name in (a.sets or D.DEV):
        for r in D.load_rows(name): docs.append((name, r["text"], None))
    for t in FIXTURES: docs.append(("fixture", t, None))
    for t in fuzz(random.Random(7), a.fuzz): docs.append(("fuzz", t, None))
    jobs = []
    for origin, text, _ in docs:
        rs = [(s, e) for s, e, *_ in rules.detect_detailed(text)]
        for v in ("vocab", "uses2"): jobs.append((origin, text, v, rs))
    tmp = tempfile.mkdtemp(prefix="h4parity_")
    fin, fout = os.path.join(tmp, "in.jsonl"), os.path.join(tmp, "out.jsonl")
    try:
        with open(fin, "w") as f:
            for origin, text, v, rs in jobs:
                u = u16_index(text)
                f.write(json.dumps({"text": text, "variant": v, "rule_spans": [[u[s], u[e]] for s, e in rs]}) + "\n")
        subprocess.run(["node", "--experimental-strip-types", "--no-warnings", os.path.join(HERE, "parity_runner.ts"), fin, fout], check=True)
        ts = [json.loads(l) for l in open(fout) if l.strip()]
    finally:
        for p in (fin, fout):
            if os.path.exists(p): os.remove(p)
        os.rmdir(tmp)
    assert len(ts) == len(jobs)
    stats = {}; bad = []
    for (origin, text, v, rs), t in zip(jobs, ts):
        py = S.analyse(text, v, rs)
        inv = {x: i for i, x in enumerate(u16_index(text))}
        m = lambda x: inv.get(x, -1)
        tsr = (t["fmt"], [(m(x), m(y)) for x, y in t["mask"]], [(m(x), m(y), r) for x, y, r in t["regions"]])
        pyr = (py.fmt, [tuple(x) for x in py.mask], [tuple(x) for x in py.regions])
        s = stats.setdefault(origin, [0, 0, 0, 0]); s[0] += 1; s[2] += len(py.mask); s[3] += len(py.regions)
        if tsr != pyr:
            s[1] += 1
            if len(bad) < 5:
                kind = "fmt" if tsr[0] != pyr[0] else "mask" if tsr[1] != pyr[1] else "regions"
                bad.append((origin, v, kind, len(text)))
    print(f"{'origin':32s} {'runs':>6s} {'diff':>5s} {'masks':>7s} {'regions':>8s}")
    for k, (n, d, mk, rg) in stats.items(): print(f"{k:32s} {n:6d} {d:5d} {mk:7d} {rg:8d}")
    tot = sum(s[1] for s in stats.values())
    for b in bad: print("DIFF", b)    # origin, variant, which field differs, text length (no text)
    print("PARITY", "PASS" if tot == 0 else f"FAIL ({tot} runs differ)")
    sys.exit(1 if tot else 0)

if __name__ == "__main__":
    main()

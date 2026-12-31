"""The app's pipeline against the Text Anonymization Benchmark (TAB; MIT, court judgments). Prints counts only.

    curl -LO https://huggingface.co/datasets/ildpil/text-anonymization-benchmark/resolve/main/echr_dev.zip && unzip echr_dev.zip
    python bench/tab_score.py echr_dev.json

Use the dev split while working. Leave echr_test for a final check.
"""
import json, os, sys, collections
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, ROOT)
rows = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
texts = {r["doc_id"]: r["text"] for r in rows}

def predict(args):
    cfg, doc = args
    os.environ.update(REDACTD_STANDARD="distilled", REDACTD_THOROUGH="distilled,gliner", DISTILLED_DIR=f"{ROOT}/browser/models/redactd-small", OPENMED_DIR="")
    import redactd.pipeline as P
    from redactd.post import Options, finalize
    mode, look = cfg
    P.SECOND_LOOK_MAX = 100_000 if look else 0
    global PL
    if "PL" not in globals(): PL = P.Pipeline.from_env(threads=1)
    text = texts[doc]
    raw, _ = PL.detect_raw(text, mode, 0.35)
    # the web app's Balanced setting: unsupported model findings under 0.65 stay visible
    raw = [s for s in raw if not (s.source == "distilled" and s.score is not None and s.score < 0.65 and "rules" not in s.sources)]
    out = {}
    for name, o in (("workplace", Options()), ("legal", Options(org_allowlist=False, drop_nonpersonal_dates=False, amounts=True))):
        out[name] = [(s.start, s.end) for s in finalize(text, raw, o)]
    return doc, out

def score(preds):
    ent = collections.Counter(); by = collections.defaultdict(collections.Counter); tp = pp = 0
    for r in rows:
        text = r["text"]; mask = bytearray(len(text)); gold = bytearray(len(text))
        for a, b in preds[r["doc_id"]]: mask[a:b] = b"\1" * (b - a)
        groups = collections.defaultdict(list)
        for m in r["entity_mentions"]: groups[m["entity_id"]].append(m)
        for ms in groups.values():
            need = [m for m in ms if m["identifier_type"] in ("DIRECT", "QUASI")]
            if not need: continue
            kind = "DIRECT" if any(m["identifier_type"] == "DIRECT" for m in need) else "QUASI"
            hit, part = True, True
            for m in need:
                a, b = m["start_offset"], m["end_offset"]; gold[a:b] = b"\1" * (b - a)
                chars = [i for i in range(a, b) if text[i].isalnum()]
                got = sum(mask[i] for i in chars)
                hit &= got == len(chars); part &= got >= len(chars) / 2
            for k in (kind, "type:" + need[0]["entity_type"]):
                by[k]["n"] += 1; by[k]["full"] += hit; by[k]["half"] += part
        for i, c in enumerate(text):
            if mask[i] and c.isalnum(): pp += 1; tp += gold[i]
    return by, tp / max(pp, 1)

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for cfg in (("standard", False), ("standard", True), ("thorough", True)):
            res = dict(ex.map(predict, [(cfg, d) for d in texts]))
            for preset in ("workplace", "legal"):
                by, prec = score({d: v[preset] for d, v in res.items()})
                print(f"== {cfg[0]} second_look={cfg[1]} {preset}: precision {100*prec:.1f}%")
                for k in sorted(by):
                    v = by[k]; print(f"   {k:16} n {v['n']:5}  fully hidden {100*v['full']/v['n']:5.1f}%  half or more {100*v['half']/v['n']:5.1f}%", flush=True)

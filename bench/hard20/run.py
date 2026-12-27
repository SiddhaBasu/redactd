import json, sys, time, urllib.request
sys.path.insert(0, sys.argv[1]); from cases import CASES
API = "https://redactd-api.fly.dev/v1/detect"
def find(text, v, nth):
    i = -1
    for _ in range(nth):
        i = text.find(v, i + 1)
        if i < 0: raise SystemExit(f"gold not found: {v!r} #{nth}")
    return i, i + len(v)
def redactd(text, mode, domain="general"):
    body = json.dumps({"text": text, "mode": mode, "domain": domain}).encode()
    for k in range(4):
        try:
            req = urllib.request.Request(API, body, {"content-type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=180))
            return [(s["start"], s["end"], s["type"]) for s in r["spans"]]
        except Exception as e:
            time.sleep(5 * (k + 1)); err = e
    raise err
from presidio_analyzer import AnalyzerEngine
eng = AnalyzerEngine()
def presidio(text): return [(r.start, r.end, r.entity_type) for r in eng.analyze(text=text, language="en")]
def score(text, spans, gold_r, gold_k):
    cov = [False] * len(text)
    for s, e, _ in spans:
        for i in range(s, e): cov[i] = True
    missed, hits = [], []
    for v, n in gold_r:
        s, e = find(text, v, n)
        if sum(cov[s:e]) < (e - s) / 2: missed.append(v if n == 1 else f"{v} (#{n})")
    for v, n in gold_k:
        s, e = find(text, v, n)
        if any(cov[s:e]): hits.append(v if n == 1 else f"{v} (#{n})")
    return missed, hits
out = []
for idx, (name, text, gr, gk) in enumerate(CASES, 1):
    runs = {"presidio": presidio(text), "standard": redactd(text, "standard"), "thorough": redactd(text, "thorough")}
    if idx == 4: runs["standard_medical"] = redactd(text, "standard", "medical"); runs["thorough_medical"] = redactd(text, "thorough", "medical")
    row = {"case": idx, "name": name, "n_redact": len(gr), "n_keep": len(gk)}
    for k, sp in runs.items():
        m, h = score(text, sp, gr, gk); row[k] = {"missed": m, "over": h, "spans": [[s, e, t, text[s:e]] for s, e, t in sp]}
    out.append(row); print(idx, name, {k: (len(row[k]["missed"]), len(row[k]["over"])) for k in runs}, flush=True)
json.dump(out, open(sys.argv[1] + "/results.json", "w"), indent=1, ensure_ascii=False)

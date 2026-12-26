"""Side-by-side comparison of redactd with other open redaction tools, all through the same scorer (bench/score.py).

    THREADS=2 LIMIT=100 python bench/compare.py                 # every tool below on the held-out sets + hard20
    python bench/compare.py presidio redactd_standard           # a subset of tools

Writes bench/out/compare.jsonl (one row per tool x set, with a per-doc_type breakdown under "by_doc_type") and
prints a summary. Hard-20 (bench/hard20/cases.py) is
scored on its own answer key: must-redact items caught, traps hit, and false-positive spans.
Every model runs locally on CPU; no document leaves the machine. Held-out sets only: no tool was tuned on them,
although redactd was tuned on dev splits of the same datasets (an advantage the others don't have).
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(HERE, "hard20"))
import torch
torch.set_num_threads(int(os.environ.get("THREADS", 2)))
import detectors
from score import score_doc, aggregate, aggregate_by, doc_type

def redactd(mode):
    os.environ.setdefault("DISTILLED_DIR", f"{ROOT}/browser/models/redactd-small")
    os.environ.setdefault("GLINER_DIR", f"{ROOT}/browser/models/gliner")
    os.environ.setdefault("OPENMED_DIR", ""); os.environ.setdefault("REDACTD_STANDARD", "distilled")
    os.environ.setdefault("REDACTD_THOROUGH", "distilled,gliner")
    os.environ["MODEL_THREADS"] = os.environ.get("THREADS", "2")
    from redactd.pipeline import Pipeline
    p = Pipeline.from_env()
    return lambda text: [(s.start, s.end, s.type) for s in p.detect(text, mode=mode)[0]]

TOOLS = {  # name -> (loader, one-line description)
    "presidio": (detectors.presidio, "Microsoft Presidio 3.8, default AnalyzerEngine (spaCy en_core_web_lg + built-in recognisers)"),
    "gliner_knowledgator": (lambda: detectors.gliner("knowledgator/gliner-pii-base-v1.0"), "GLiNER PII base (Knowledgator), threshold 0.3"),
    "gliner_nvidia": (lambda: detectors.gliner("nvidia/gliner-PII"), "NVIDIA GLiNER-PII, threshold 0.3"),
    "gliner_gretel": (lambda: detectors.gliner("gretelai/gretel-gliner-bi-large-v1.0"), "Gretel GLiNER bi-encoder large, threshold 0.3"),
    "gliner_urchade": (lambda: detectors.gliner("urchade/gliner_multi_pii-v1"), "GLiNER multilingual PII (urchade), threshold 0.3"),
    "openmed_base": (lambda: detectors.openmed("Base-184M"), "OpenMed PII SuperClinical Base 184M token classifier"),
    "redactd_fast": (lambda: redactd("rules"), "redactd Fast: rules only"),
    "redactd_standard": (lambda: redactd("standard"), "redactd Standard (default): rules + redactd-small"),
    "redactd_thorough": (lambda: redactd("thorough"), "redactd Thorough: rules + redactd-small + GLiNER"),
}
SETS = ["eval_gretel_fin_holdout", "eval_nemotron_fin_structured", "eval_gretel_en", "eval_nemotron_med"]

def hard20(f):
    from cases import CASES
    def find(t, v, n):
        i = -1
        for _ in range(n): i = t.find(v, i + 1)
        return i, i + len(v)
    caught = n = traps = fp = 0
    for _, text, gr, gk in CASES:
        cov = [False] * len(text); sp = f(text)
        for s, e, *_ in sp:
            for i in range(max(0, s), min(len(text), e)): cov[i] = True
        gold = [find(text, v, k) for v, k in gr]
        for s, e in gold: n += 1; caught += sum(cov[s:e]) >= (e - s) / 2
        for v, k in gk: s, e = find(text, v, k); traps += any(cov[s:e])
        fp += sum(1 for s, e, *_ in sp if not any(s < b and e > a for a, b in gold))
    return {"caught": caught, "n": n, "traps": traps, "n_traps": sum(len(c[3]) for c in CASES), "fp_spans": fp}

def rescore():
    """Recompute every metric from saved predictions (bench/out/preds) without running any model."""
    import glob
    gold = {s: {json.loads(l)["id"]: json.loads(l) for l in open(f"{ROOT}/data/eval/{s}.jsonl")} for s in SETS}
    old = {(r["tool"], r["set"]): r for r in map(json.loads, open(f"{ROOT}/bench/out/compare.jsonl"))}
    for p in sorted(glob.glob(f"{ROOT}/bench/out/preds/*.jsonl")):
        base = os.path.basename(p)[:-6]; s = next(x for x in SETS if base.endswith("_" + x)); tool = base[:-len(s) - 1]
        xs = list(map(json.loads, open(p)))
        per = [score_doc(gold[s][x["id"]]["text"], gold[s][x["id"]]["spans"], x["spans"]) for x in xs]
        keep = {k: old.get((tool, s), {}).get(k) for k in ("ms_per_1k_chars", "threads", "load_s")}
        old[(tool, s)] = {"tool": tool, "set": s, "docs": len(per), **aggregate(per), **keep,
                          "by_doc_type": aggregate_by(per, [doc_type(gold[s][x["id"]]) for x in xs])}
    with open(f"{ROOT}/bench/out/compare.jsonl", "w") as out:
        for r in old.values(): out.write(json.dumps(r) + "\n")

if __name__ == "__main__" and sys.argv[1:] == ["--rescore"]:
    rescore(); sys.exit()

if __name__ == "__main__":
    names = sys.argv[1:] or list(TOOLS)
    limit = int(os.environ.get("LIMIT", 100))
    out = open(f"{ROOT}/bench/out/compare.jsonl", "a")
    for name in names:
        t0 = time.time(); f = TOOLS[name][0](); load_s = time.time() - t0
        for s in (os.environ["SETS"].split(",") if os.environ.get("SETS") is not None else SETS):
            if not s: continue
            rows = [json.loads(l) for l in open(f"{ROOT}/data/eval/{s}.jsonl")][:limit]
            per, preds, t0 = [], [], time.time()
            for r in rows:
                pr = f(r["text"]); preds.append({"id": r["id"], "spans": [list(x[:3]) for x in pr]})
                per.append(score_doc(r["text"], r["spans"], pr))
            dt = time.time() - t0; chars = sum(len(r["text"]) for r in rows)
            os.makedirs(f"{ROOT}/bench/out/preds", exist_ok=True)      # predictions only (offsets + type), no text
            with open(f"{ROOT}/bench/out/preds/{name}{os.environ.get('TAG', '')}_{s}.jsonl", "w") as pf:
                for x in preds: pf.write(json.dumps(x) + "\n")
            res = {"tool": name + os.environ.get("TAG", ""), "set": s, "docs": len(rows), **aggregate(per), "ms_per_1k_chars": round(dt / chars * 1e6, 1),
                   "threads": torch.get_num_threads(), "load_s": round(load_s, 1), "by_doc_type": aggregate_by(per, [doc_type(r) for r in rows])}
            print(json.dumps(res), flush=True); out.write(json.dumps(res) + "\n"); out.flush()
        res = {"tool": name + os.environ.get("TAG", ""), "set": "hard20", **hard20(f)}
        print(json.dumps(res), flush=True); out.write(json.dumps(res) + "\n"); out.flush()

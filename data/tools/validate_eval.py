"""Validate synthetic eval sets: schema, offsets, labels, tiers, overlaps and annotation consistency.

    python data/tools/validate_eval.py data/eval/dev_work.jsonl [more.jsonl ...]

Checks per document: unique id; spans inside the text; text[start:end] non-empty with no outer whitespace; label in
redactd.coarse.COARSE; tier equals bench/taxonomy.tier(label); no overlapping spans; and consistency: every other
whole-word occurrence of a gold DIRECT value (>= 4 chars) must also be inside gold spans (whitespace between adjacent spans, e.g. first + last name, is allowed). Prints counts only
(never document text) and exits non-zero on any error. The generators additionally assert text[start:end] == value
for every span as it is written (data/tools/synth_common.Doc.build).
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
from taxonomy import tier
from redactd.coarse import COARSE

def check(path):
    errs = {}; ids = set(); n = 0
    def err(k): errs[k] = errs.get(k, 0) + 1
    for line in open(path):
        r = json.loads(line); n += 1; t = r["text"]
        if r["id"] in ids: err("duplicate id")
        ids.add(r["id"])
        cover = [False] * (len(t) + 1)
        sp = sorted(r["spans"], key=lambda s: (s["start"], s["end"]))
        for a, b in zip(sp, sp[1:]):
            if a["end"] > b["start"]: err("overlapping spans")
        for s in sp:
            if not (0 <= s["start"] < s["end"] <= len(t)): err("offset out of range"); continue
            v = t[s["start"]:s["end"]]
            if v != v.strip(): err("outer whitespace in value")
            if s["label"] not in COARSE: err("label not in COARSE")
            if tier(s["label"]) != s["tier"]: err("tier mismatch")
            for i in range(s["start"], s["end"]): cover[i] = True
        for s in sp:
            if s["tier"] != "direct": continue
            v = t[s["start"]:s["end"]]
            if len(v) < 4: continue
            for m in re.finditer(r"(?<![\w.@-])" + re.escape(v) + r"(?![\w@-]|\.\w)", t):
                if not all(cover[i] or t[i].isspace() for i in range(m.start(), m.end())): err(f"unlabelled repeat of a gold direct value ({s['label']})")
    return n, errs

if __name__ == "__main__":
    bad = False
    for p in sys.argv[1:]:
        n, errs = check(p)
        print(f"{os.path.relpath(p, ROOT)}: {n} docs, " + ("OK" if not errs else "ERRORS " + json.dumps(errs)))
        bad |= bool(errs)
    sys.exit(1 if bad else 0)

"""H1/H6 shared data layer: finalised findings on DEV sets, gold-overlap labels, features, and an evaluator that
re-scores a document after the verifier drops findings. DEV sets only (bench/devtools.py refuses anything else).

A verifier decision is taken per distinct VALUE in a document, not per occurrence: the product's zero-leak invariant
(post.close_leaks) redacts a value at all of its occurrences, so a value is dropped only when every occurrence is
droppable (none protected) and the max verifier P(PII) over its occurrences is below the cut-off.
"""
from __future__ import annotations
import os, re, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
import devtools
from gold_policy import excluded
from score import score_doc, aggregate
from redactd.post import finalize, Options
from redactd.types import DIRECT_TYPES

DEV = devtools.DEV
MODE_SOURCES = {"standard": {"rules", "distilled"}, "thorough": {"rules", "distilled", "gliner"}}
CTX = 64

def load(mode="standard", sets=DEV, policy=False):
    """-> list of docs: {set, id, text, gold, fin:[Span]}"""
    docs = []
    for name in sets:
        for r, sp in devtools.raw_spans(name):
            sp = [s for s in sp if s.source in MODE_SOURCES[mode]]
            fin = finalize(r["text"], sp, Options())
            gold = [g for g in r["spans"] if not (policy and excluded(r["text"][g["start"]:g["end"]], g["label"]))]
            docs.append({"set": name, "id": r["id"], "text": r["text"], "gold": gold, "fin": fin})
    return docs

def protected(sp):
    return "rules" in sp.sources or sp.source == "rules"

def label(doc, sp):
    """1 if the finding overlaps any gold span (span_precision's notion of a true positive), else 0."""
    return int(any(g["start"] < sp.end and sp.start < g["end"] for g in doc["gold"]))

_TOK = re.compile(r"[A-Za-z]+|\d+|[^\sA-Za-z\d]")
def shape(v):
    s = re.sub(r"[A-Z]", "X", v); s = re.sub(r"[a-z]", "x", s); s = re.sub(r"\d", "d", s)
    return re.sub(r"(.)\1+", r"\1\1", s)[:12]

def ctx_tokens(t):
    return [x.lower() for x in _TOK.findall(t)]

def rows(docs):
    """One row per finalised finding: (doc index, finding index, dict of dense features, list of sparse tokens, y, protected)."""
    out = []
    for di, d in enumerate(docs):
        text = d["text"]; n = len(text); fin = d["fin"]
        vals = collections.Counter(text[s.start:s.end] for s in fin)
        for fi, sp in enumerate(fin):
            v = text[sp.start:sp.end]; L = text[max(0, sp.start - CTX):sp.start]; R = text[sp.end:sp.end + CTX]
            line_l = L.split("\n")[-1]; line_r = R.split("\n")[0]
            alpha = sum(c.isalpha() for c in v); dig = sum(c.isdigit() for c in v); up = sum(c.isupper() for c in v)
            f = {
                "score": sp.score if sp.score is not None else -1.0, "n_sources": len(sp.sources), "len": len(v),
                "n_words": len(v.split()), "digit_share": dig / max(1, len(v)), "alpha_share": alpha / max(1, len(v)),
                "upper_share": up / max(1, alpha), "starts_upper": float(v[:1].isupper()), "all_caps": float(alpha > 0 and up == alpha),
                "has_at": float("@" in v), "n_occ": vals[v], "n_occ_text": text.count(v), "rel_pos": sp.start / max(1, n),
                "colon_left": float(line_l.rstrip().endswith((":", "=", "|", ","))), "quote_left": float(line_l.rstrip()[-1:] in "\"'"),
                "line_start": float(line_l.strip() == ""), "line_end": float(line_r.strip() == ""),
                "left_upper_word": float(bool(re.search(r"[A-Z][a-z]+\s*$", line_l))),
                "src_rules": float("rules" in sp.sources), "src_distilled": float("distilled" in sp.sources),
                "src_gliner": float("gliner" in sp.sources), "src_prop": float("propagated" in sp.sources),
                "doc_len": n, "n_fin": len(fin), "direct_type": float(sp.type in DIRECT_TYPES),
            }
            toks = [f"T={sp.type}", f"S={sp.source}", f"LB={sp.label}", f"SH={shape(v)}"]
            toks += ["SRCS=" + "+".join(sorted(sp.sources))]
            toks += [f"L:{w}" for w in ctx_tokens(line_l)[-6:]] + [f"R:{w}" for w in ctx_tokens(line_r)[:4]]
            toks += [f"LL:{w}" for w in ctx_tokens(line_l)[-2:]]
            toks += [f"V:{w}" for w in ctx_tokens(v)[:6]]
            toks += [f"T={sp.type}|L1:{w}" for w in ctx_tokens(line_l)[-1:]]
            out.append((di, fi, f, toks, label(d, sp), protected(sp)))
    return out

def apply(docs, rows_, p, thr, droppable=lambda sp, v: True):
    """Drop non-protected values whose max P(PII) over all occurrences is < thr. -> pooled metrics dict."""
    by_doc = collections.defaultdict(dict)
    for (di, fi, *_), pi in zip(rows_, p): by_doc[di][fi] = pi
    per = []
    for di, d in enumerate(docs):
        text = d["text"]; fin = d["fin"]; pd = by_doc.get(di, {})
        keepv = collections.defaultdict(bool)
        for fi, sp in enumerate(fin):
            v = text[sp.start:sp.end]
            if protected(sp) or not droppable(sp, v) or pd.get(fi, 1.0) >= thr: keepv[v] = True
            else: keepv[v] |= False
        preds = [(sp.start, sp.end, sp.type) for sp in fin if keepv[text[sp.start:sp.end]]]
        per.append(score_doc(text, d["gold"], preds))
    return aggregate(per)

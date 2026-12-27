"""H1/H6 shared data layer: finalised findings on DEV sets, gold-overlap labels, features, and an evaluator that
re-scores a document after the verifier drops findings. DEV sets only (bench/devtools.py refuses anything else).

A verifier decision is taken per distinct VALUE in a document, not per occurrence: the product's zero-leak invariant
(post.close_leaks) redacts a value at all of its occurrences, so a value is dropped only when every occurrence is
droppable (none protected) and the max verifier P(PII) over its occurrences is below the cut-off.
"""
from __future__ import annotations
import os, re, sys, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))
sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
import devtools
from gold_policy import excluded
from score import score_doc, aggregate
from redactd.post import finalize, Options, Span
from redactd import rules
from redactd.types import DIRECT_TYPES

OLD_DEV = list(devtools.DEV)                       # the sets rules/thresholds were tuned on
NEW_DEV = ["dev_work", "dev_finance_v2", "dev_work_hard", "dev_finance_hard", "dev_payments_struct"]   # synthetic, untuned
DEV = OLD_DEV + NEW_DEV
PRIMARY = ["eval_nemotron_fin", "dev_nemotron_fin_structured", "dev_work", "dev_finance_v2", "dev_work_hard", "dev_finance_hard"]
SECONDARY = ["eval_gretel_fin", "dev_nemotron_med", "dev_payments_struct"]
MODE_SOURCES = {"standard": {"rules", "distilled"}, "thorough": {"rules", "distilled", "gliner"}}
CTX = 64

def load_rows(name):
    assert name in DEV, f"{name} is not a dev set"
    return [json.loads(l) for l in open(f"{ROOT}/data/eval/{name}.jsonl")]

def raw_spans(name, sensitivity=0.35, floor=0.15):
    """Same cut-offs as bench/devtools.raw_spans; reads the Standard-only cache when present. Joined by line order
    (ids are checked as a staleness test only)."""
    rows = load_rows(name)
    path = f"{ROOT}/bench/out/raw_std_{name}.jsonl"
    if not os.path.exists(path): path = f"{ROOT}/bench/out/raw_{name}.jsonl"
    raws = [json.loads(l) for l in open(path)]
    assert [x["id"] for x in raws] == [r["id"] for r in rows], f"stale cache for {name}: re-run research/h1/cache_std.py"
    out = []
    for r, x in zip(rows, raws):
        sp = [Span(s, e, t, "rules", None, rid, [], ["rules"]) for s, e, t, rid in rules.detect_detailed(r["text"])]
        for s, e, t, src, sc, lab in x["raw"]:
            if sc >= (max(floor, sensitivity - 0.2) if src == "gliner" else sensitivity): sp.append(Span(s, e, t, src, sc, lab, [], [src]))
        out.append((r, sp))
    return out

def load(mode="standard", sets=DEV, policy=False):
    """-> list of docs: {set, doc_type, id, text, gold, fin:[Span]}"""
    docs = []
    for name in sets:
        for r, sp in raw_spans(name):
            sp = [s for s in sp if s.source in MODE_SOURCES[mode]]
            fin = finalize(r["text"], sp, Options())
            gold = [g for g in r["spans"] if not (policy and excluded(r["text"][g["start"]:g["end"]], g["label"]))]
            docs.append({"set": name, "doc_type": r.get("doc_type") or r.get("domain"), "id": r["id"], "text": r["text"], "gold": gold, "fin": fin})
    return docs

# ---------------------------------------------------------------- never-un-redact guard (FP-AUDIT.md (b) shapes)
_CRED_LEFT = re.compile(r"(pass(word|code|phrase)?|pwd|pin|token|secret|api[ _-]?key|cookie|session|ssn|social security|"
                        r"national id|passport|licen[cs]e|tax id|tin|ein|account|acct|iban|policy|claim|member id|"
                        r"customer id|employee id|card)\W{0,4}$", re.I)
_DOB_CUE = re.compile(r"(birth|dob|born|d\.o\.b)", re.I)
_EXP_CUE = re.compile(r"(exp|expiry|expiration|valid thru|valid through|good thru|mm\s*/\s*yy)", re.I)
_EXPIRY = re.compile(r"(0[1-9]|1[0-2])\s*[/-]\s*(\d{2}|20\d{2})")
_BARE_NUM = re.compile(r"[\d][\d,.' ]*")
_TAG_LEFT = re.compile(r"</?\s*$"); _TAG_RIGHT = re.compile(r"^\s*/?>")
# v3 (after CRITIQUE-EXP-001-002 and FP-AUDIT-2): ADDRESS and SECRET are never dropped at all.
NEVER_TYPES = {"NAME", "CONTACT", "GOV_ID", "FIN_ID", "NETWORK", "ADDRESS", "SECRET"}
_DELIMS = ("|", "\t", ",", ";")

def _column_header(t, ls, sp):
    """For a value in a delimited table row, the header cell of its column: the first line of the contiguous block of
    lines that share the row's delimiter (skipping separator rows like |---|). '' if not a table row."""
    le = t.find("\n", sp.end); le = len(t) if le < 0 else le
    line = t[ls:le]
    d = next((c for c in _DELIMS if line.count(c) >= 2), None)
    if d is None: return ""
    col = t[ls:sp.start].count(d); start = ls
    while start > 0:
        ps = t.rfind("\n", 0, start - 1) + 1; prev = t[ps:start - 1]
        if prev.count(d) < 2: break
        start = ps
    hdr = t[start:t.find("\n", start) if t.find("\n", start) >= 0 else len(t)]
    cells = hdr.split(d)
    return cells[col] if col < len(cells) else ""

def guarded(doc, sp, fin=None):
    """True if the verifier may NEVER drop this finding (v3). Covers the audit's real-PII shapes:
    - rule/checksum backing; NAME/CONTACT/GOV_ID/FIN_ID/NETWORK/ADDRESS/SECRET findings (ADDRESS and SECRET added in v3);
    - any digit-bearing non-DATE value (ages, salaries, policy/claim numbers, oddly formatted IDs);
    - DATE findings that are bare numbers (partial salary "155" of "155,000") or glued to more digits / thousands separators;
    - card-expiry shapes (MM/YY, MM/YYYY) or an expiry cue nearby;
    - DATE after a birth cue on the left (64 chars) OR under a table column header with a birth cue (distant header);
    - anything right after a credential/ID label;
    - DEMOGRAPHIC/HEALTH/DATE on a line holding a person-name finding (DATE added in v3: card rows);
    - XML/markup tag names (<Tag> / </Tag>): never dropped here, routed to H4 as a markup rule."""
    if protected(sp) or sp.type in NEVER_TYPES: return True
    t = doc["text"]; v = t[sp.start:sp.end]
    ls = t.rfind("\n", 0, sp.start) + 1; le = t.find("\n", sp.end); le = len(t) if le < 0 else le
    left = t[max(ls, sp.start - CTX):sp.start]; wide_left = t[max(0, sp.start - CTX):sp.start]
    right = t[sp.end:sp.end + 4]
    if sp.type != "DATE" and any(c.isdigit() for c in v): return True
    if sp.type == "DATE":
        if _BARE_NUM.fullmatch(v.strip()): return True
        if re.match(r"^[,.]?\d", right) or re.search(r"\d[,.]?$", t[max(0, sp.start - 2):sp.start]): return True
        if _EXPIRY.fullmatch(v.strip()) or _EXP_CUE.search(wide_left[-24:]): return True
        if _DOB_CUE.search(wide_left) or _DOB_CUE.search(_column_header(t, ls, sp)): return True
    if _CRED_LEFT.search(left.rstrip()): return True
    if _TAG_LEFT.search(t[max(0, sp.start - 3):sp.start]) and _TAG_RIGHT.search(t[sp.end:sp.end + 3]): return True
    if sp.type in ("DEMOGRAPHIC", "HEALTH", "DATE"):
        for o in (fin if fin is not None else doc["fin"]):
            if o.type == "NAME" and ls <= o.start and o.end <= le: return True
    return False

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

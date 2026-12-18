"""H4 prototype: redactd.post.finalize with the B13 hooks, without editing product code.
Order (B13): trim/snap -> MARKUP MASK drop/trim -> drop_unsupported -> merge -> filters -> propagate -> MASK again
(propagation must not write into names) -> close_leaks -> MASK again -> terms -> ROLE retype / institution_ids -> keep_last4 -> trim.
Rule-backed spans are never dropped or trimmed by the mask; a mask range that a rule span overlaps is removed from the mask."""
from __future__ import annotations
import os, sys
from bisect import bisect_right
from dataclasses import dataclass
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../..")))
from redactd.post import (Span, Options, trim_bounds, snap_digits, above_threshold, outside_placeholders, drop_unsupported, merge_spans,
                          passes_filters, propagate_spans, close_leaks, apply_terms, keep_last4, norm_term, _has_alnum)
import structure as S

@dataclass
class H4:
    mask: bool = False
    variant: str = "vocab"
    roles: bool = False
    institution_ids: str = "redact"     # "redact" | "keep"

def _ruled(sp): return sp.source == "rules" or "rules" in sp.sources

def apply_mask(text, spans, mask):
    """Drop non-rule spans wholly inside the mask; cut masked characters off partial overlaps (keep value pieces)."""
    if not mask: return spans
    starts = [a for a, _ in mask]; out = []
    for sp in spans:
        if _ruled(sp) or sp.source in ("manual", "custom"): out.append(sp); continue
        i = max(0, bisect_right(starts, sp.start) - 1); pieces = []; cur = sp.start
        while i < len(mask) and mask[i][0] < sp.end:
            a, b = mask[i]
            if b > cur:
                if a > cur: pieces.append((cur, min(a, sp.end)))
                cur = max(cur, b)
            i += 1
        if cur < sp.end: pieces.append((cur, sp.end))
        if pieces == [(sp.start, sp.end)]: out.append(sp); continue
        for a, b in pieces:
            a, b = trim_bounds(text, a, b)
            if b > a and _has_alnum(text[a:b]):
                out.append(Span(a, b, sp.type, sp.source, sp.score, sp.label, sp.why + [TRIM_WHY], list(sp.sources)))
    return out

TRIM_WHY = "trimmed off a markup name"
def _passes(text, sp, o, allow):
    """passes_filters, except that a value piece trimmed off a markup name is exempt from the model-only shape check
    (implausible()): "?32JOHN DOE" -> "JOHN DOE" is a value, not a capitalised label. Done by presenting the piece as
    rule-backed to that one check; no other filter reads `sources`."""
    if TRIM_WHY in sp.why and sp.type in ("SECRET", "DATE"):
        sp = Span(sp.start, sp.end, sp.type, sp.source, sp.score, sp.label, sp.why, list(sp.sources) + ["rules"])
    return passes_filters(text, sp, o, allow)

def finalize_h4(text, raw, o: Options | None = None, h: H4 | None = None):
    o = o or Options(); h = h or H4()
    allow = frozenset(norm_term(t) for t in o.allow_terms if norm_term(t))
    kept = []
    for sp in raw:
        s, e = trim_bounds(text, sp.start, sp.end)
        if e <= s or not above_threshold(sp, o): continue
        if sp.source not in ("manual", "custom"): s, e = snap_digits(text, s, e)
        kept.append(Span(s, e, sp.type, sp.source, sp.score, sp.label, list(sp.why), list(sp.sources)))
    st = None
    if h.mask or h.roles:
        st = S.analyse(text, h.variant, [(sp.start, sp.end) for sp in kept if _ruled(sp)])
    mask = []
    if h.mask and st:
        rule = sorted((sp.start, sp.end) for sp in kept if _ruled(sp))
        mask = [(a, b) for a, b in st.mask if not any(rs < b and a < re_ for rs, re_ in rule)]
    kept = apply_mask(text, kept, mask)
    kept = drop_unsupported(outside_placeholders(text, kept), o)
    merged = [sp for sp in merge_spans(text, kept) if _passes(text, sp, o, allow)]
    out = apply_mask(text, propagate_spans(text, merged), mask)
    out = [sp for sp in outside_placeholders(text, out) if _passes(text, sp, o, allow)]
    out = merge_spans(text, out) if mask else out
    out = apply_mask(text, close_leaks(text, out, o, allow), mask)
    out = apply_terms(text, out, o.custom_terms, o.allow_terms)
    if h.roles and st:
        res = []
        for sp in out:
            role = S.role_at(st, sp.start, sp.end)
            if role == "institution" and not (S.role_at(st, sp.start, sp.start + 1) == S.role_at(st, sp.end - 1, sp.end) == "institution"):
                role = "unknown"          # a span crossing out of an institution region is never treated as institution
            if role == "institution":
                if h.institution_ids == "keep" and sp.type in ("NAME", "ORG", "ADDRESS", "FIN_ID", "GOV_ID"): continue
                if sp.type == "NAME": sp = Span(sp.start, sp.end, "ORG", sp.source, sp.score, sp.label, sp.why + ["institution slot"], sp.sources)
            res.append(sp)
        out = res
    if o.keep_last4: out = keep_last4(text, out)
    res = []
    for sp in out:
        s, e = trim_bounds(text, sp.start, sp.end)
        if e > s: sp.start, sp.end = s, e; res.append(sp)
    return res

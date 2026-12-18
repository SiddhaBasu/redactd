"""H4b prototype (research only): type values by their specification-defined position in NACHA and EDIFACT.

    field_spans(text) -> [(start, end, type, label)]

Field table: research/experiments/EXP-004.md (Nacha Operating Rules record layouts; UN/EDIFACT NAD / FII / CTA).
Linear, ASCII-only, no regex on input. Blank fields and fields without a letter are skipped.
"""
from __future__ import annotations

def _alpha(c): return ("a" <= c <= "z") or ("A" <= c <= "Z")
def _trim(t, a, b):
    while a < b and t[a] in " \t\r": a += 1
    while b > a and t[b - 1] in " \t\r": b -= 1
    return a, b

def _emit(out, t, a, b, typ, label):
    a, b = _trim(t, a, b)
    if b > a and any(_alpha(c) for c in t[a:b]): out.append((a, b, typ, label))

# ---------------------------------------------------------------- NACHA
NACHA_CORPORATE_SEC = {"CCD", "CTX"}
def nacha(t, out):
    lines = t.split("\n")
    if not t.isascii() or not lines or not lines[0].startswith("101") or sum(1 for l in lines if l[:1] in "15678 9") < len(lines) - 1: return
    pos = 0; sec = ""
    for l in lines:
        n = len(l); rt = l[:1]
        if rt == "1":
            _emit(out, t, pos + 40, pos + min(n, 63), "ORG", "nacha_destination_name")
            _emit(out, t, pos + 63, pos + min(n, 86), "ORG", "nacha_origin_name")
        elif rt == "5":
            _emit(out, t, pos + 4, pos + min(n, 20), "ORG", "nacha_company_name")
            sec = l[50:53]
        elif rt == "6":
            _emit(out, t, pos + 54, pos + min(n, 76), "ORG" if sec in NACHA_CORPORATE_SEC else "NAME", "nacha_individual_name")
        pos += n + 1

# ---------------------------------------------------------------- EDIFACT
def _segments(t):
    """[(seg_start, seg_end)] split on unescaped ' (release character ?)."""
    out = []; n = len(t); i = 0; s = 0
    while i < n:
        c = t[i]
        if c == "?": i += 2; continue
        if c == "'": out.append((s, i)); s = i + 1
        i += 1
    if s < n: out.append((s, n))
    return out

def _split(t, a, b, sep):
    """[(start, end)] pieces of t[a:b] split on unescaped sep."""
    out = []; i = a; s = a
    while i < b:
        c = t[i]
        if c == "?": i += 2; continue
        if c == sep: out.append((s, i)); s = i + 1
        i += 1
    out.append((s, min(i, b)))
    return out

NAD_ELEMENTS = {4: ("NAME", "edi_nad_party_name"), 5: ("ADDRESS", "edi_nad_street"), 6: ("ADDRESS", "edi_nad_city"),
                7: ("ADDRESS", "edi_nad_subdivision"), 8: ("ADDRESS", "edi_nad_postcode")}
def edifact(t, out):
    s = t.lstrip(" \t\r\n")
    if not (s.startswith("UNA") or s.startswith("UNB+") or s.startswith("UNH+")): return
    for a, b in _segments(t):
        a, _ = _trim(t, a, b)
        while a < b and t[a] == "\n": a += 1
        tag = t[a:a + 3]
        if tag not in ("NAD", "FII", "CTA"): continue
        els = _split(t, a, b, "+")          # els[0] is the tag; element k is els[k]
        if tag == "NAD":
            for k, (typ, lab) in NAD_ELEMENTS.items():
                if k < len(els):
                    for ca, cb in _split(t, *els[k], ":"): _emit(out, t, ca, cb, typ, lab)
        elif tag == "FII":
            if len(els) > 2:
                c = _split(t, *els[2], ":")
                if len(c) > 1: _emit(out, t, *c[1], "NAME", "edi_fii_account_holder")
                if len(c) > 2: _emit(out, t, *c[2], "NAME", "edi_fii_account_holder")
            if len(els) > 3:
                c = _split(t, *els[3], ":")
                if len(c) > 6: _emit(out, t, *c[6], "ORG", "edi_fii_institution_name")
                if len(c) > 7: _emit(out, t, *c[7], "ADDRESS", "edi_fii_branch_place")
        elif tag == "CTA" and len(els) > 2:
            c = _split(t, *els[2], ":")
            if len(c) > 1: _emit(out, t, *c[1], "NAME", "edi_cta_contact_name")

def field_spans(text: str, which: str = "all") -> list[tuple[int, int, str, str]]:
    out: list = []
    if which in ("all", "nacha"): nacha(text, out)
    if which in ("all", "edi"): edifact(text, out)
    return out
